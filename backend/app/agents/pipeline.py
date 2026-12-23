"""The agent pipeline: recon, taint, chains, verify, report. Publishes progress before each step."""
from __future__ import annotations

import time
from collections.abc import Callable
from functools import lru_cache

import structlog
from langgraph.graph import END, START, StateGraph

from app.agents.chain import run_chain_agent
from app.agents.recon import run_recon_agent
from app.agents.report import run_report_agent
from app.agents.state import PipelineState
from app.agents.taint import run_taint_agent
from app.agents.verify import run_verify_agent
from app.core.grading import compute_grade, summarize
from app.core.ingestion import ProjectManifest
from app.core.models import ScanResult, ScanStatus
from app.scanners.base import StaticFinding

log = structlog.get_logger()

# Node name -> (function, status shown while it runs, log line)
STEPS: dict[str, tuple[Callable, ScanStatus, str]] = {
    "recon": (run_recon_agent, ScanStatus.MAPPING, "Mapping entry points, logins and settings"),
    "taint": (run_taint_agent, ScanStatus.TAINT, "Following user input through the code"),
    "chain": (run_chain_agent, ScanStatus.CHAINS, "Checking which weaknesses combine"),
    "verify": (run_verify_agent, ScanStatus.VERIFYING, "Re-reading the code behind each finding"),
    "report": (run_report_agent, ScanStatus.REPORTING, "Writing the report in plain English"),
}


@lru_cache(maxsize=1)
def _graph():
    graph = StateGraph(PipelineState)
    previous = START
    for name, (fn, _, _) in STEPS.items():
        graph.add_node(name, fn)
        graph.add_edge(previous, name)
        previous = name
    graph.add_edge(previous, END)
    return graph.compile()


def run_pipeline(
    scan_id: str,
    manifest: ProjectManifest,
    static_findings: list[StaticFinding],
    repo_name: str,
    on_step: Callable[[ScanStatus, str], None],
    warnings: list[str] | None = None,
    started_at: float | None = None,
) -> ScanResult:
    started_at = started_at or time.time()
    names = list(STEPS)

    def announce(name: str) -> None:
        _, status, line = STEPS[name]
        on_step(status, line)

    announce(names[0])
    final: dict = {}
    initial = PipelineState(scan_id=scan_id, manifest=manifest, static_findings=static_findings,
                            warnings=warnings or [])
    for mode, chunk in _graph().stream(initial, stream_mode=["updates", "values"]):
        if mode == "values":
            final = chunk
            continue
        for name in chunk:
            following = names.index(name) + 1
            if following < len(names):
                announce(names[following])

    findings = final.get("findings", [])
    incomplete = final.get("incomplete", False)
    score, grade = compute_grade(findings)
    log.info("pipeline_done", scan_id=scan_id, findings=len(findings), incomplete=incomplete)
    return ScanResult(
        scan_id=scan_id,
        repo_name=repo_name,
        findings=findings,
        summary=summarize(findings),
        languages=manifest.language_labels,
        files_scanned=len(manifest.files),
        duration_seconds=time.time() - started_at,
        framework=manifest.framework,
        grade=None if incomplete else grade,
        risk_score=score,
        warnings=final.get("warnings", []),
    )
