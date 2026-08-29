"""
Report Agent — rewrites findings in plain English for non-developers.
Jargon is banned unless immediately explained.
"""
from __future__ import annotations

import structlog
from langchain_core.messages import HumanMessage, SystemMessage

from app.core.llm import get_llm
from app.core.models import Finding
from app.agents.state import PipelineState

log = structlog.get_logger()

SYSTEM_PROMPT = """You are writing a security report for a non-technical founder who built their app with AI tools.
They have no security background. They need to understand:
1. What is the risk in plain English
2. How an attacker would actually exploit it (concrete, no jargon)
3. How to fix it (copy-paste code they can use right now)

Rules:
- Never use jargon without immediately explaining it in parentheses
- Write like you're explaining to a smart friend who is not a programmer
- Keep descriptions to 2-4 sentences — clear and direct
- The attacker scenario should be a concrete story: "An attacker visits your app and..."
- Focus on real-world impact: "this means anyone can read your users' passwords"

You will receive a finding and must return ONLY a JSON object with these improved fields:
{
  "title": "Non-technical title — what can go wrong",
  "description": "2-4 sentences plain English. What is the risk. Who is affected.",
  "attacker_scenario": "Concrete step-by-step story of how an attacker exploits this. No jargon."
}

Do not change severity, code snippets, or file locations. Only improve the text."""


def _improve_finding_text(finding: Finding) -> tuple[str, str, str]:
    """Use LLM to rewrite title/description/scenario in plain English."""
    llm = get_llm()
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=(
            f"Vulnerability type: {finding.vuln_type}\n"
            f"Severity: {finding.severity.value}\n"
            f"File: {finding.file}:{finding.line}\n"
            f"Current title: {finding.title}\n"
            f"Current description: {finding.description}\n"
            f"Current attacker scenario: {finding.attacker_scenario}\n"
            f"Vulnerable code:\n{finding.vuln_code}\n"
            f"Fixed code:\n{finding.fix_code}\n\n"
            "Rewrite for a non-technical founder. Return JSON only."
        )),
    ]

    try:
        import json
        response = llm.invoke(messages)
        raw = response.content

        if "```json" in raw:
            raw = raw.split("```json")[1].split("```")[0]
        elif "```" in raw:
            raw = raw.split("```")[1].split("```")[0]

        data = json.loads(raw.strip())
        return (
            data.get("title") or finding.title,
            data.get("description") or finding.description,
            data.get("attacker_scenario") or finding.attacker_scenario,
        )
    except Exception:
        return finding.title, finding.description, finding.attacker_scenario


def run_report_agent(state: PipelineState) -> PipelineState:
    """Rewrite all verified findings in plain English."""
    log.info("report_agent_start", scan_id=state.scan_id)
    state.current_step = "report"
    state.log_line = "Writing your plain-English security report..."

    improved: list[Finding] = []

    for finding in state.verified_findings:
        state.log_line = f"Writing up: {finding.vuln_type}..."
        title, desc, scenario = _improve_finding_text(finding)
        improved.append(finding.model_copy(update={
            "title": title,
            "description": desc,
            "attacker_scenario": scenario,
        }))

    state.final_findings = improved
    log.info("report_agent_done", findings=len(improved))
    return state
