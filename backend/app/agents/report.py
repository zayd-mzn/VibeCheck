"""Report agent: rewrites findings for people with no security background."""
from __future__ import annotations

import json

import structlog

from app.agents.parsing import extract_list
from app.agents.state import PipelineState
from app.core.config import settings
from app.core.llm import ask
from app.core.models import Finding
from app.scanners.secrets import redact

log = structlog.get_logger()

SYSTEM_PROMPT = """You write security reports for founders who built their app with AI tools and have
no security background.

For each finding write:
- title: what can go wrong, under 12 words, no jargon ("Anyone can read every customer's email")
- description: 2-3 short sentences. What the problem is and who it affects.
- attacker_scenario: 2-4 short sentences telling a concrete story ("An attacker opens ...").

Rules: explain any technical term in a few words the first time. Be accurate: describe only what the
finding says and never exaggerate. For desktop, command-line or embedded programs do not talk about
visitors or websites. Do not include working exploit payloads.

Return a JSON array with one object per finding:
{"index": <same index>, "title": "...", "description": "...", "attacker_scenario": "..."}"""

_FIELDS = ("title", "description", "attacker_scenario")


def _rewrite(findings: list[Finding]) -> list[Finding]:
    payload = [{"index": i, **f.model_dump(mode="json", exclude={"id", "fix_code"})}
               for i, f in enumerate(findings)]
    rewrites = {str(r.get("index")): r
                for r in extract_list(ask(SYSTEM_PROMPT, json.dumps(payload, indent=1)))}
    return [
        f.model_copy(update={
            field: redact(str(text)) for field in _FIELDS
            if (text := rewrites.get(str(i), {}).get(field))
        })
        for i, f in enumerate(findings)
    ]


def run_report_agent(state: PipelineState) -> dict:
    improved: list[Finding] = []
    failed = False
    for start in range(0, len(state.findings), settings.report_batch_size):
        batch = state.findings[start:start + settings.report_batch_size]
        try:
            improved += _rewrite(batch)
        except Exception as exc:
            log.error("report_failed", scan_id=state.scan_id, error=str(exc)[:300])
            improved += batch
            failed = True
    warnings = ["Some explanations are more technical than usual."] if failed else []
    return {"findings": improved, "warnings": warnings}
