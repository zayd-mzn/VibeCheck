"""
Taint Agent — traces user-controlled input from source to dangerous sink
across file boundaries. This is the core differentiator over plain Semgrep.
"""
from __future__ import annotations

import json
from pathlib import Path

import structlog
from langchain_core.messages import HumanMessage, SystemMessage

from app.core.llm import get_llm
from app.agents.state import PipelineState
from app.agents.utils import extract_json

log = structlog.get_logger()

SYSTEM_PROMPT = """You are a security expert specializing in taint analysis.
Your job is to trace user-controlled input from its entry point to dangerous sinks,
following the data across function calls, assignments, and module boundaries.

Sources (user-controlled input):
- request.args, request.form, request.json, request.data (Flask)
- req.body, req.query, req.params (Express)
- URL path parameters (e.g. <int:user_id>)
- File upload contents
- HTTP headers (User-Agent, Referer, X-Forwarded-For, Cookie)
- WebSocket messages

Sinks (dangerous operations):
- SQL: cursor.execute(), db.execute(), raw string SQL, f-strings in queries
- Shell: os.system(), subprocess.run/call/Popen, eval(), exec()
- Files: open() with user-controlled path, send_file(), Path() with user input
- HTML: render_template_string(), dangerouslySetInnerHTML, Response(user_input)
- Deserialize: pickle.loads(), yaml.load() without SafeLoader, eval()
- Redirect: redirect(user_input) without validation
- Log: logging with sensitive data (passwords, tokens)

For each taint path you find, produce a JSON object:
{
  "vuln_type": "SQL Injection",
  "severity": "CRITICAL",
  "source": {"type": "query_param", "name": "id", "file": "...", "line": 23},
  "sink": {"type": "sql_execute", "file": "...", "line": 47},
  "trace": ["app/routes/users.py:23 → get_users()", "app/db/queries.py:15 → run_query()"],
  "sanitized": false,
  "title": "User-controlled 'id' parameter flows unsanitized into SQL query",
  "description": "Plain English explanation of what this means for a non-developer",
  "attacker_scenario": "An attacker could send ?id=1 UNION SELECT... to dump the entire database",
  "vuln_code": "exact vulnerable code snippet (multi-line OK)",
  "fix_code": "corrected version of the same snippet",
  "file": "the PRIMARY file where the vulnerability lives",
  "line": 47
}

Return a JSON array of all taint paths found. If none found, return [].
Only include taint paths you can CONFIRM from the code. No speculation."""


def _read_all_files(manifest, max_chars: int = 100000) -> str:
    """Read all code files, prioritizing smaller files to maximize coverage."""
    chunks = []
    total = 0
    sorted_files = sorted(manifest.files, key=lambda f: f.size_bytes)

    for fi in sorted_files:
        if total >= max_chars:
            break
        try:
            content = Path(fi.abs_path).read_text(errors="ignore")
            truncated = content[:min(len(content), max_chars - total)]
            chunks.append(f"=== {fi.rel_path} ===\n{truncated}")
            total += len(truncated)
        except Exception:
            pass

    return "\n\n".join(chunks)


def run_taint_agent(state: PipelineState) -> PipelineState:
    """Run the Taint Agent and update taint_findings in state."""
    log.info("taint_agent_start", scan_id=state.scan_id)
    state.current_step = "taint"
    state.log_line = "Tracing user input through your code..."

    manifest = state.manifest
    if not manifest:
        return state

    file_contents = _read_all_files(manifest)
    from app.scanners.static import format_static_findings_for_agent
    static_summary = format_static_findings_for_agent(state.static_findings)

    llm = get_llm()
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=(
            f"Attack surface map from reconnaissance:\n{state.attack_surface}\n\n"
            f"Static analysis pre-scan results (use as hints, not final answer):\n{static_summary}\n\n"
            f"Full codebase:\n{file_contents}\n\n"
            "Trace all taint paths and return the JSON array."
        )),
    ]

    try:
        response = llm.invoke(messages)
        raw = response.content

        findings = extract_json(raw)
        if not isinstance(findings, list):
            findings = []

        state.taint_findings = findings
        log.info("taint_agent_done", findings=len(findings))

    except Exception as exc:
        log.error("taint_agent_error", error=str(exc))
        state.taint_findings = []

    return state
