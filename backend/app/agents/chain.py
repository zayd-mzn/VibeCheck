"""Chain agent: finds attacks that need several weaknesses at once."""
from __future__ import annotations

import json

import structlog

from app.agents.parsing import extract_list
from app.agents.state import Candidate, PipelineState
from app.core.llm import ask

log = structlog.get_logger()

SYSTEM_PROMPT = """You are a penetration tester who specialises in combining weaknesses.
Find attack paths that need two or more of the listed weaknesses together, for example:
- endpoint without auth + SQL injection = anyone can dump the database
- upload without type check + public upload folder = running code on the server
- stored XSS + a page admins open = admin account takeover
- information leak + memory overflow = reliable code execution
- weak token signing + admin route = privilege escalation
- no rate limit + login endpoint = password guessing at scale

Only combine weaknesses that appear in the input. Do not repeat a single finding as a chain, and
do not invent files or lines.

Return a JSON array, or [] if there is no real chain. Each entry:
{
  "vuln_type": "Chained: Unauthenticated SQL Injection",
  "severity": "CRITICAL|HIGH|MEDIUM|LOW",
  "cwe": "CWE-89",
  "owasp": "A03:2021 or null",
  "chain_components": ["No login check on /api/users", "SQL injection in get_users()"],
  "title": "...",
  "description": "plain English: what the combination allows",
  "attacker_scenario": "the steps, in order",
  "file": "file where the chain is best broken",
  "line": 47,
  "vuln_code": "the exact vulnerable lines",
  "fix_code": "the corrected lines"
}"""


def run_chain_agent(state: PipelineState) -> dict:
    known = [
        c.model_dump(mode="json", exclude={"attacker_scenario", "fix_code", "chain_components"})
        for c in [*state.taint_findings, *state.recon_findings]
    ]
    if len(known) < 2 and not (known and state.attack_surface):
        return {}

    prompt = (f"Attack surface map:\n{state.attack_surface or '(not available)'}\n\n"
              f"Weaknesses found so far:\n{json.dumps(known, indent=1)}")
    try:
        findings = [Candidate.from_raw(i) for i in extract_list(ask(SYSTEM_PROMPT, prompt))]
    except Exception as exc:
        log.error("chain_failed", scan_id=state.scan_id, error=str(exc)[:300])
        return {"incomplete": True,
                "warnings": ["We couldn't check how weaknesses combine with each other."]}
    log.info("chain_done", scan_id=state.scan_id, findings=len(findings))
    return {"chain_findings": findings}
