"""
Chain Agent — finds vulnerabilities that only exist in combination.
No scanner catches these because each component looks safe in isolation.
"""
from __future__ import annotations

import json

import structlog
from langchain_core.messages import HumanMessage, SystemMessage

from app.core.llm import get_llm
from app.agents.state import PipelineState
from app.agents.utils import extract_json

log = structlog.get_logger()

SYSTEM_PROMPT = """You are an expert penetration tester who specializes in chained vulnerabilities —
attack paths that require combining multiple weaknesses that each look harmless alone.

Common chains to look for:
- Unauth endpoint + SQL injection → unauthenticated database dump (CRITICAL)
- IDOR (no ownership check) + sensitive data → any user reads any user's data (HIGH)
- File upload (no type validation) + publicly served upload dir → webshell upload → RCE (CRITICAL)
- Stored XSS + admin views that content → admin account takeover (HIGH)
- Weak JWT (algorithm=none or weak secret) + privileged route → privilege escalation (HIGH)
- DEBUG=True + error pages that expose internals → info disclosure → easier attacks (MEDIUM)
- SSRF + internal service → lateral movement (HIGH)
- Path traversal + file read → sensitive file exposure (HIGH)
- Open redirect + OAuth flow → token theft (HIGH)
- Missing rate limit + login endpoint → credential stuffing (HIGH)

For each chain you find, produce:
{
  "vuln_type": "Chained: Unauthenticated SQLi",
  "severity": "CRITICAL",
  "chain_components": ["Missing authentication on /api/users", "SQL injection in get_users()"],
  "title": "Any visitor on the internet can dump your entire user database",
  "description": "Plain English: what this means, who is affected",
  "attacker_scenario": "Step-by-step what an attacker would do (no working exploit, just concrete)",
  "file": "primary file",
  "line": 47,
  "vuln_code": "the critical vulnerable snippet",
  "fix_code": "the fix snippet",
  "trace": ["step 1", "step 2"]
}

Return a JSON array. Return [] if no chains found.
Do not duplicate findings already clearly covered by taint analysis."""


def run_chain_agent(state: PipelineState) -> PipelineState:
    """Run the Chain Agent and update chain_findings in state."""
    log.info("chain_agent_start", scan_id=state.scan_id)
    state.current_step = "chains"
    state.log_line = "Checking for chained vulnerability combinations..."

    llm = get_llm()
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=(
            f"Attack surface map:\n{state.attack_surface}\n\n"
            f"Taint analysis findings ({len(state.taint_findings)} found):\n"
            f"{json.dumps(state.taint_findings, indent=2)[:8000]}\n\n"
            "Identify any chained vulnerabilities. Return the JSON array."
        )),
    ]

    try:
        response = llm.invoke(messages)
        raw = response.content

        findings = extract_json(raw)
        if not isinstance(findings, list):
            findings = []

        state.chain_findings = findings
        log.info("chain_agent_done", findings=len(findings))

    except Exception as exc:
        log.error("chain_agent_error", error=str(exc))
        state.chain_findings = []

    return state
