"""Verify agent: merges candidates from every source, then re-reads the code to drop false alarms."""
from __future__ import annotations

import json
import uuid

import structlog

from app.agents.context import lines_around
from app.agents.parsing import extract_list
from app.agents.state import Candidate, PipelineState
from app.core.config import settings
from app.core.ingestion import ProjectManifest
from app.core.llm import ask
from app.core.models import Confidence, Finding, Severity
from app.scanners.base import StaticFinding
from app.scanners.secrets import redact

log = structlog.get_logger()

SYSTEM_PROMPT = """You are a senior security engineer doing the final check on possible findings.
For each one, read the numbered code around it and decide:
1. Is the flaw really there?
2. Is it already handled: parameterised queries, escaping, validation, bounds checks, global auth
   middleware, framework defaults?
3. Can it be reached, or is it dead code, a test or an example?

Discard a finding only when the code shows it is handled, unreachable or harmless. Never discard one
for repeating another: if two entries describe the same flaw in the same statement, keep both and set
duplicate_of on the weaker one. An entry with chain_components combines other findings; its parts are
not duplicates of it. Values shown as *** are real secrets we masked; do not discard a
hardcoded credential because of the masking, only if it is clearly a test or placeholder value.

confidence:
- "Confirmed": the full path is visible and nothing stops it
- "Likely": strong evidence, some of the path is not visible
- "Possible": suspicious, but context we cannot see may protect it

severity: correct it if it is wrong for the real impact.

Return a JSON array with one entry per finding, in the same order:
{
  "id": "<same id>",
  "verdict": "keep" | "discard",
  "duplicate_of": "<id of the better entry, or null>",
  "severity": "CRITICAL|HIGH|MEDIUM|LOW",
  "confidence": "Confirmed" | "Likely" | "Possible",
  "reason": "one sentence",
  "line": 47,
  "vuln_code": "the exact vulnerable lines, without line numbers",
  "fix_code": "corrected lines, ready to paste, in the project's language"
}
Always give a working fix_code. For secrets, load the value from an environment variable."""

# Memory-corruption ids that different tools use for the same bug
_SAME_CWE = {"CWE-119": "overflow", "CWE-120": "overflow", "CWE-121": "overflow",
             "CWE-122": "overflow", "CWE-787": "overflow", "CWE-676": "overflow",
             "CWE-259": "CWE-798",
             "CWE-321": "CWE-798"}


def _same_flaw(a: Candidate | Finding, b: Candidate | Finding, distance: int = 1) -> bool:
    if a.file != b.file or abs(a.line - b.line) > distance:
        return False
    if a.cwe and b.cwe:
        return _SAME_CWE.get(a.cwe, a.cwe) == _SAME_CWE.get(b.cwe, b.cwe)
    return True


def _from_static(f: StaticFinding) -> Candidate:
    return Candidate(
        vuln_type="Hardcoded Secret" if f.tool == "secrets" else f.rule_id.replace("-", " "),
        severity=f.severity,
        title=f.rule_id if f.tool == "secrets" else f.message.split(". ")[0][:160],
        file=f.file, line=f.line, description=f.message, vuln_code=f.code_snippet,
        cwe=f.cwe, owasp=f.owasp,
    )


def collect_candidates(state: PipelineState) -> list[Candidate]:
    """Everything worth verifying, best evidence first, without repeats."""
    static = sorted((f for f in state.static_findings if f.severity != Severity.LOW),
                    key=lambda f: (f.tool != "secrets", f.severity.rank))
    unique: list[Candidate] = []
    for c in [*state.taint_findings, *state.recon_findings, *map(_from_static, static)]:
        source = state.manifest.find(c.file)
        if source:
            c = c.model_copy(update={"file": source.rel_path})
        if not any(_same_flaw(c, seen) for seen in unique):
            unique.append(c)
    # Chains point at the same lines as their parts on purpose
    return sorted([*state.chain_findings, *unique], key=lambda c: c.severity.rank)


def _drop_repeats(findings: list[Finding]) -> list[Finding]:
    """Corrected line numbers can reveal that two findings are one flaw."""
    unique: list[Finding] = []
    for f in findings:
        if f.chain_components or not any(
            _same_flaw(f, seen, distance=0) for seen in unique if not seen.chain_components
        ):
            unique.append(f)
    return unique


def _to_finding(c: Candidate, verdict: dict | None) -> Finding:
    v = verdict or {}
    source_line = str(v.get("line") or "")
    return Finding(
        id=str(uuid.uuid4()),
        severity=Severity.parse(v["severity"]) if v.get("severity") else c.severity,
        # No verdict means nobody double-checked it
        confidence=Confidence.parse(v.get("confidence"), Confidence.POSSIBLE),
        title=c.title,
        file=c.file,
        line=int(source_line) if source_line.isdigit() else c.line,
        description=c.description,
        attacker_scenario=c.attacker_scenario,
        vuln_code=redact(str(v.get("vuln_code") or c.vuln_code)),
        fix_code=redact(str(v.get("fix_code") or c.fix_code)),
        vuln_type=c.vuln_type,
        chain_components=c.chain_components,
        cwe=c.cwe,
        owasp=c.owasp,
    )


def _is_duplicate(cid: str, candidates: dict[str, Candidate], verdicts: dict[str, dict]) -> bool:
    """
    Accept the model's duplicate_of only when it is plausible: the other entry is kept, close by,
    and neither is a chain. Otherwise a real flaw could vanish from the report.
    """
    other_id = str(verdicts.get(cid, {}).get("duplicate_of"))
    if other_id == cid or other_id not in candidates or other_id not in verdicts:
        return False
    this, other, verdict = candidates[cid], candidates[other_id], verdicts[other_id]
    return (
        this.file == other.file
        and abs(this.line - other.line) <= 3
        and not this.chain_components and not other.chain_components
        and str(verdict.get("verdict")).lower() != "discard"
        and str(verdict.get("duplicate_of")) not in candidates
    )


def _verify_batch(manifest: ProjectManifest, batch: list[tuple[str, Candidate]]) -> dict[str, dict]:
    payload = [
        {"id": cid, "finding": c.model_dump(mode="json", exclude={"attacker_scenario"}),
         "code": lines_around(manifest, c.file, c.line)}
        for cid, c in batch
    ]
    verdicts = extract_list(ask(SYSTEM_PROMPT, redact(json.dumps(payload, indent=1))))
    return {str(v.get("id")): v for v in verdicts}


def run_verify_agent(state: PipelineState) -> dict:
    candidates = collect_candidates(state)
    warnings: list[str] = []
    if len(candidates) > settings.max_findings:
        warnings.append(f"We found {len(candidates)} possible issues and kept the "
                        f"{settings.max_findings} most severe. Fix those, then scan again.")
        candidates = candidates[:settings.max_findings]

    # Neighbours go in the same batch, so repeats can be spotted
    candidates = sorted(candidates, key=lambda c: (c.file, c.line))
    numbered = [(str(i), c) for i, c in enumerate(candidates)]
    findings: list[Finding] = []
    unverified = 0
    for start in range(0, len(numbered), settings.verify_batch_size):
        batch = numbered[start:start + settings.verify_batch_size]
        try:
            verdicts = _verify_batch(state.manifest, batch)
        except Exception as exc:
            log.error("verify_failed", scan_id=state.scan_id, error=str(exc)[:300])
            verdicts = {}
            unverified += len(batch)
        for cid, candidate in batch:
            verdict = verdicts.get(cid)
            if _is_duplicate(cid, dict(batch), verdicts):
                log.info("finding_merged", scan_id=state.scan_id, title=candidate.title)
                continue
            if verdict and str(verdict.get("verdict")).lower() == "discard":
                log.info("finding_discarded", scan_id=state.scan_id, title=candidate.title,
                         reason=verdict.get("reason"))
                continue
            findings.append(_to_finding(candidate, verdict))

    if unverified:
        warnings.append(f"{unverified} finding(s) could not be double-checked. "
                        "They are marked Possible.")
    findings = _drop_repeats(sorted(findings, key=lambda f: f.severity.rank))
    log.info("verify_done", scan_id=state.scan_id, kept=len(findings), candidates=len(candidates))
    return {"findings": findings, "warnings": warnings}
