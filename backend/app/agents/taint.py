"""Taint agent: follows untrusted input to dangerous operations, across files."""
from __future__ import annotations

import structlog

from app.agents.context import pack_files
from app.agents.parsing import extract_list
from app.agents.state import Candidate, PipelineState
from app.core.config import settings
from app.core.languages import get_registry
from app.core.llm import ask, explain
from app.scanners.base import StaticFinding
from app.scanners.secrets import redact

log = structlog.get_logger()

SYSTEM_PROMPT = """You are a senior security engineer specialising in taint analysis.
Trace attacker-controlled input from where it enters to dangerous operations, following it through
calls, assignments and files. In C, C++ and unsafe Rust also look for memory-safety bugs:
overflows, out-of-bounds access, use after free, double free, integer overflow in sizes, and
format strings. These need no web route: any untrusted file, argument or packet is a source.

Also report broken object ownership checks (IDOR), server-side request forgery, open redirects,
mass assignment and weak cryptography used for security.

SOURCES AND SINKS FOR THIS PROJECT
{guide}

Rules:
- Code lines are numbered "12| code". Use those numbers for "line".
- Report only paths you can show in the code. If input is properly handled (parameterised query,
  output escaping, bounds check, allow-list), do not report it.
- One entry per distinct flaw. Do not report hardcoded secrets; they are handled elsewhere.
- The project may arrive in parts. Report what you can see in this part.

Return a JSON array, or [] if there is nothing. Each entry:
{{
  "vuln_type": "SQL Injection",
  "severity": "CRITICAL|HIGH|MEDIUM|LOW",
  "cwe": "CWE-89",
  "owasp": "A03:2021, or null when no category fits (most memory bugs)",
  "title": "...",
  "description": "plain English: input X reaches operation Y because ...",
  "attacker_scenario": "what an attacker would do",
  "file": "file containing the dangerous operation",
  "line": 47,
  "vuln_code": "the exact vulnerable lines, without line numbers",
  "fix_code": "the corrected lines, ready to paste"
}}"""


def _hints(findings: list[StaticFinding], cap: int = 60) -> str:
    ranked = sorted((f for f in findings if f.tool != "secrets"), key=lambda f: f.severity.rank)
    return "\n".join(
        f"- [{f.tool}] {f.file}:{f.line} {f.rule_id}: {f.message[:200]}"
        f" | {redact(f.code_snippet)[:120]}" for f in ranked[:cap]
    ) or "(none)"


def run_taint_agent(state: PipelineState) -> dict:
    manifest = state.manifest
    system = SYSTEM_PROMPT.format(guide=get_registry().taint_guide(manifest.languages))
    batches, unread = pack_files(manifest.files, settings.context_chars, settings.max_taint_batches)

    findings: list[Candidate] = []
    failures: list[Exception] = []
    for number, code in enumerate(batches, 1):
        prompt = (
            f"Framework: {manifest.framework or 'none detected'}\n\n"
            f"Attack surface map:\n{state.attack_surface or '(not available)'}\n\n"
            f"Hints from static scanners, which may be wrong:\n{_hints(state.static_findings)}\n\n"
            f"Source code, part {number} of {len(batches)}:\n{code}"
        )
        try:
            findings += [Candidate.from_raw(i) for i in extract_list(ask(system, prompt))]
        except Exception as exc:
            log.error("taint_failed", scan_id=state.scan_id, batch=number, error=str(exc)[:300])
            failures.append(exc)

    # Both detection agents got nothing: this is not a scan, so say why instead of reporting.
    if failures and len(failures) == len(batches) and not state.attack_surface:
        raise explain(failures[-1])

    warnings = []
    if failures:
        warnings.append(f"The AI review failed on {len(failures)} of {len(batches)} parts of the code.")
    if unread:
        warnings.append(f"The project is large: the AI did not fully read {unread} lower-priority "
                        "file(s). Static scanners still covered them.")
    log.info("taint_done", scan_id=state.scan_id, findings=len(findings), batches=len(batches))
    return {"taint_findings": findings, "warnings": warnings, "incomplete": bool(failures)}
