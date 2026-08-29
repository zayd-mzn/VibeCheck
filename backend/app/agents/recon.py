"""
Recon Agent — maps the attack surface:
  - HTTP routes and their auth coverage
  - Authentication mechanisms
  - User input entry points
  - Hardcoded secrets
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

SYSTEM_PROMPT = """You are a senior security engineer performing reconnaissance on a codebase.
Your job is to produce an attack surface map that will be used by other security agents.

You must identify:
1. All HTTP routes/endpoints (method, path, handler function name, file:line)
2. Authentication coverage: which routes are protected and which are not
3. All places where user input enters the system (form fields, query params, file uploads, headers, cookies, JSON body)
4. Hardcoded secrets: API keys, passwords, tokens, connection strings with credentials
5. Database access patterns: raw queries vs ORM, query construction methods
6. Security misconfigurations: DEBUG=True, CORS wildcard, exposed admin routes

Output a structured JSON object with these keys:
{
  "routes": [{"method": "GET", "path": "/api/users", "file": "...", "line": 47, "auth_protected": false, "handler": "get_users"}],
  "auth_mechanisms": ["JWT", "session", "none"],
  "unprotected_routes": ["/api/users", "/api/admin"],
  "input_sources": [{"type": "query_param", "name": "id", "file": "...", "line": 47}],
  "hardcoded_secrets": [{"type": "API_KEY", "file": "...", "line": 12, "preview": "sk-...***"}],
  "raw_queries": [{"file": "...", "line": 34, "snippet": "..."}],
  "misconfigs": [{"issue": "DEBUG=True", "file": "...", "line": 18}]
}

Be precise and thorough. Only include items you can confirm from the code. Do not invent findings."""


def _read_relevant_files(manifest, max_chars: int = 80000) -> str:
    """Read entry points and key files, truncating to fit context."""
    chunks = []
    total = 0

    # Prioritize entry points and route files
    priority_keywords = ["route", "view", "controller", "auth", "config", "settings", "app", "main", "server", "index"]

    def priority(f):
        name = Path(f.rel_path).stem.lower()
        return (
            -3 if f.is_entry_point else
            -2 if any(k in name for k in priority_keywords) else
            -1
        )

    sorted_files = sorted(manifest.files, key=priority)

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


def run_recon_agent(state: PipelineState) -> PipelineState:
    """Run the Recon Agent and update attack_surface in state."""
    log.info("recon_agent_start", scan_id=state.scan_id)
    state.current_step = "recon"
    state.log_line = "Mapping routes, auth, and input sources..."

    manifest = state.manifest
    if not manifest:
        state.error = "No manifest available"
        return state

    file_contents = _read_relevant_files(manifest)
    file_tree = manifest.file_tree

    llm = get_llm()
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=(
            f"Project file tree:\n{file_tree}\n\n"
            f"Framework detected: {manifest.framework or 'unknown'}\n\n"
            f"Code contents:\n{file_contents}\n\n"
            "Produce the attack surface map JSON."
        )),
    ]

    try:
        response = llm.invoke(messages)
        raw = response.content

        log.info("recon_agent_raw_response", length=len(raw), preview=raw[:300])

        parsed = extract_json(raw)
        state.attack_surface = json.dumps(parsed, indent=2)
        log.info("recon_agent_done",
                 routes=len(parsed.get("routes", [])),
                 secrets=len(parsed.get("hardcoded_secrets", [])))

    except json.JSONDecodeError:
        # If LLM returned non-JSON, store raw text — downstream agents can still use it
        state.attack_surface = raw
        log.warning("recon_agent_json_parse_failed")
    except Exception as exc:
        log.error("recon_agent_error", error=str(exc))
        state.error = str(exc)

    return state
