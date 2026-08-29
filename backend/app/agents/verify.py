"""
Verify Agent — reduces false positives.
Re-reads each finding, checks for missed sanitization, confirms exploitability.
Precision over recall: one trusted finding beats ten dismissed ones.
"""
from __future__ import annotations

import json
import uuid
from pathlib import Path

import structlog
from langchain_core.messages import HumanMessage, SystemMessage

from app.core.llm import get_llm
from app.core.models import Finding, Severity, Confidence
from app.agents.state import PipelineState
from app.agents.utils import extract_json

log = structlog.get_logger()

SYSTEM_PROMPT = """You are a senior security engineer doing final verification of potential vulnerabilities.
For each finding provided, you must:

1. Re-read the relevant code and confirm the vulnerability exists
2. Check if there is sanitization or validation that was missed:
   - Parameterized queries (not just escaping)
   - HTML encoding / escaping
   - Input validation before the sink
   - Authentication middleware applied globally
   - Framework-level protections (e.g. Django ORM auto-escaping)
3. Check if the endpoint is actually reachable (not dead code, not behind a feature flag)
4. Assign confidence:
   - "Confirmed": you can trace the exact vulnerable path with no sanitization
   - "Likely": strong evidence but some uncertainty about execution path
   - "Possible": suspicious pattern but could be protected by context not visible

IMPORTANT: Be conservative. Only confirm what you can prove from the code.
A false positive destroys user trust more than a missed true positive.

For each finding, output:
{
  "id": "<same id passed in>",
  "verdict": "keep" | "discard",
  "confidence": "Confirmed" | "Likely" | "Possible",
  "reason": "brief explanation of your decision",
  "refined_title": "improved plain-English title if needed",
  "refined_description": "improved plain-English description if needed",
  "refined_vuln_code": "corrected code snippet if needed",
  "refined_fix_code": "corrected fix snippet if needed"
}

Return a JSON array with one entry per input finding."""


def _get_file_context(manifest, file_path: str, line: int, context_lines: int = 30) -> str:
    """Read the file and return lines around the vulnerability."""
    full_path = Path(manifest.root) / file_path
    if not full_path.exists():
        # Try to find by basename
        for f in manifest.files:
            if Path(f.rel_path).name == Path(file_path).name:
                full_path = Path(f.abs_path)
                break

    try:
        lines = full_path.read_text(errors="ignore").splitlines()
        start = max(0, line - context_lines - 1)
        end = min(len(lines), line + context_lines)
        numbered = [f"{i+1:4d}  {l}" for i, l in enumerate(lines[start:end], start=start)]
        return "\n".join(numbered)
    except Exception:
        return "(file not readable)"


def _normalize_finding(raw: dict, idx: int) -> dict:
    """Ensure raw finding dict has required fields with defaults."""
    raw.setdefault("id", str(idx))
    raw.setdefault("severity", "MEDIUM")
    raw.setdefault("vuln_type", raw.get("vuln_type", "Security Issue"))
    raw.setdefault("title", raw.get("title", "Untitled finding"))
    raw.setdefault("description", raw.get("description", ""))
    raw.setdefault("attacker_scenario", raw.get("attacker_scenario", ""))
    raw.setdefault("file", raw.get("file", "unknown"))
    raw.setdefault("line", raw.get("line", 0))
    raw.setdefault("vuln_code", raw.get("vuln_code", ""))
    raw.setdefault("fix_code", raw.get("fix_code", ""))
    raw.setdefault("chain_components", raw.get("chain_components", []))
    return raw


def run_verify_agent(state: PipelineState) -> PipelineState:
    """Verify all candidate findings, filter false positives."""
    log.info("verify_agent_start", scan_id=state.scan_id)
    state.current_step = "verify"
    state.log_line = "Verifying findings and removing false positives..."

    # Merge taint + chain findings, assign temp IDs
    all_raw = []
    for i, f in enumerate(state.taint_findings):
        all_raw.append(_normalize_finding(dict(f), i))
    for i, f in enumerate(state.chain_findings):
        normalized = _normalize_finding(dict(f), len(state.taint_findings) + i)
        normalized["is_chain"] = True
        all_raw.append(normalized)

    if not all_raw:
        state.verified_findings = []
        return state

    # Build context for each finding
    findings_with_context = []
    for f in all_raw:
        ctx = _get_file_context(state.manifest, f["file"], f["line"])
        findings_with_context.append({
            "finding": f,
            "file_context": ctx,
        })

    llm = get_llm()

    # Process in batches of 5 to avoid context overflow
    verified: list[Finding] = []
    batch_size = 5

    for batch_start in range(0, len(findings_with_context), batch_size):
        batch = findings_with_context[batch_start:batch_start + batch_size]

        batch_text = json.dumps(
            [{"id": b["finding"]["id"],
              "finding": b["finding"],
              "file_context": b["file_context"]}
             for b in batch],
            indent=2
        )

        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=(
                f"Verify these {len(batch)} findings:\n\n{batch_text}"
            )),
        ]

        try:
            response = llm.invoke(messages)
            raw = response.content

            verdicts = extract_json(raw)
            if not isinstance(verdicts, list):
                verdicts = []

            verdict_map = {str(v["id"]): v for v in verdicts}

            for fc in batch:
                f = fc["finding"]
                fid = str(f["id"])
                verdict = verdict_map.get(fid, {})

                if verdict.get("verdict") == "discard":
                    log.info("finding_discarded", id=fid, reason=verdict.get("reason", ""))
                    continue

                # Apply refinements
                title = verdict.get("refined_title") or f["title"]
                desc = verdict.get("refined_description") or f["description"]
                vuln_code = verdict.get("refined_vuln_code") or f["vuln_code"]
                fix_code = verdict.get("refined_fix_code") or f["fix_code"]
                confidence_str = verdict.get("confidence", "Likely")

                try:
                    confidence = Confidence(confidence_str)
                except ValueError:
                    confidence = Confidence.LIKELY

                try:
                    severity = Severity(f["severity"].upper())
                except ValueError:
                    severity = Severity.MEDIUM

                verified.append(Finding(
                    id=str(uuid.uuid4()),
                    severity=severity,
                    confidence=confidence,
                    title=title,
                    file=f["file"],
                    line=f["line"],
                    description=desc,
                    attacker_scenario=f["attacker_scenario"],
                    vuln_code=vuln_code,
                    fix_code=fix_code,
                    vuln_type=f["vuln_type"],
                    chain_components=f.get("chain_components", []),
                ))

        except Exception as exc:
            log.error("verify_batch_error", error=str(exc), batch=batch_start)
            # On error, keep findings with Possible confidence rather than dropping them
            for fc in batch:
                f = fc["finding"]
                try:
                    severity = Severity(f["severity"].upper())
                except ValueError:
                    severity = Severity.MEDIUM

                verified.append(Finding(
                    id=str(uuid.uuid4()),
                    severity=severity,
                    confidence=Confidence.POSSIBLE,
                    title=f["title"],
                    file=f["file"],
                    line=f["line"],
                    description=f["description"],
                    attacker_scenario=f["attacker_scenario"],
                    vuln_code=f["vuln_code"],
                    fix_code=f["fix_code"],
                    vuln_type=f["vuln_type"],
                    chain_components=f.get("chain_components", []),
                ))

    # Sort by severity
    sev_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
    verified.sort(key=lambda x: sev_order.get(x.severity.value, 4))

    state.verified_findings = verified
    log.info("verify_agent_done",
             kept=len(verified),
             discarded=len(all_raw) - len(verified))

    return state
