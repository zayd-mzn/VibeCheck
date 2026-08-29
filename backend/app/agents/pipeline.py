"""
LangGraph pipeline — wires all agents into a stateful graph.
Progress updates are published to Redis so the frontend can poll/stream them.
"""
from __future__ import annotations

import json
import time
from typing import Callable, Optional

import structlog
from langgraph.graph import StateGraph, END

from app.agents.state import PipelineState
from app.agents.recon import run_recon_agent
from app.agents.taint import run_taint_agent
from app.agents.chain import run_chain_agent
from app.agents.verify import run_verify_agent
from app.agents.report import run_report_agent
from app.core.models import ScanStatus, ScanProgress, ScanResult

log = structlog.get_logger()

# Map pipeline step names to ScanStatus + step index
STEP_META = {
    "recon":   (ScanStatus.MAPPING,    0),
    "taint":   (ScanStatus.TAINT,      2),
    "chains":  (ScanStatus.CHAINS,     3),
    "verify":  (ScanStatus.VERIFYING,  3),
    "report":  (ScanStatus.REPORTING,  4),
}


def _build_graph() -> StateGraph:
    graph = StateGraph(PipelineState)

    graph.add_node("recon",  run_recon_agent)
    graph.add_node("taint",  run_taint_agent)
    graph.add_node("chains", run_chain_agent)
    graph.add_node("verify", run_verify_agent)
    graph.add_node("report", run_report_agent)

    graph.set_entry_point("recon")
    graph.add_edge("recon",  "taint")
    graph.add_edge("taint",  "chains")
    graph.add_edge("chains", "verify")
    graph.add_edge("verify", "report")
    graph.add_edge("report", END)

    return graph.compile()


_compiled_graph = None

def get_graph():
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = _build_graph()
    return _compiled_graph


def _publish_progress(redis_client, scan_id: str, status: ScanStatus,
                      step: int, log_line: str):
    """Push progress update to Redis channel."""
    progress = ScanProgress(
        scan_id=scan_id,
        status=status,
        step=step,
        log_line=log_line,
    )
    redis_client.set(
        f"vibecheck:progress:{scan_id}",
        progress.model_dump_json(),
        ex=3600,
    )
    redis_client.publish(f"vibecheck:stream:{scan_id}", progress.model_dump_json())


def run_pipeline(
    scan_id: str,
    manifest,
    static_findings: list,
    redis_client,
    repo_name: str,
) -> ScanResult:
    """Run the full agent pipeline and return a ScanResult."""
    start_time = time.time()

    state = PipelineState(
        scan_id=scan_id,
        manifest=manifest,
        static_findings=static_findings,
    )

    _publish_progress(redis_client, scan_id, ScanStatus.MAPPING, 0,
                      "Mapping your codebase...")

    graph = get_graph()

    try:
        # Use invoke() to get the complete final state.
        final_state = graph.invoke(state)

        if isinstance(final_state, dict):
            for k, v in final_state.items():
                if hasattr(state, k) and v is not None:
                    setattr(state, k, v)
        elif isinstance(final_state, PipelineState):
            state = final_state

        if state.error:
            log.error("pipeline_error", scan_id=scan_id, error=state.error)

    except Exception as exc:
        log.error("pipeline_error", scan_id=scan_id, error=str(exc))
        _publish_progress(redis_client, scan_id, ScanStatus.ERROR, 0, str(exc))
        raise

    # Finalize
    duration = time.time() - start_time
    findings = state.final_findings if state.final_findings else state.verified_findings

    log.info("pipeline_findings_debug",
             final_findings=len(state.final_findings),
             verified_findings=len(state.verified_findings),
             using=len(findings))

    summary = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for f in findings:
        summary[f.severity.value] = summary.get(f.severity.value, 0) + 1

    result = ScanResult(
        scan_id=scan_id,
        repo_name=repo_name,
        findings=findings,
        summary=summary,
        languages=manifest.languages,
        files_scanned=len(manifest.files),
        duration_seconds=duration,
    )

    # Store result in Redis (1 hour TTL)
    redis_client.set(
        f"vibecheck:result:{scan_id}",
        result.model_dump_json(),
        ex=3600,
    )

    _publish_progress(redis_client, scan_id, ScanStatus.DONE, 4,
                      f"Done! Found {sum(summary.values())} issues.")

    log.info("pipeline_complete",
             scan_id=scan_id,
             duration=f"{duration:.1f}s",
             findings=len(findings))

    return result
