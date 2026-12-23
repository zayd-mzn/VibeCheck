"""Recon agent: maps the attack surface and reports risky settings."""
from __future__ import annotations

import json

import structlog

from app.agents.context import pack_files
from app.agents.parsing import extract_object
from app.agents.state import Candidate, PipelineState
from app.core.config import settings
from app.core.languages import get_registry
from app.core.llm import ask

log = structlog.get_logger()

SYSTEM_PROMPT = """You are a senior security engineer doing reconnaissance on a codebase.
Produce an attack surface map that other security agents will use.

ENTRY POINTS: every place outside input enters. HTTP routes, GraphQL, WebSocket and RPC handlers,
command-line arguments, sockets, message queues, parsed files, exported contract or library
functions. Decide for each one whether authentication or authorisation protects it (decorators,
middleware, route groups, guards, session checks, modifiers). Do not mark deliberately public
pages such as /, /health, login or static files as problems.

MISCONFIGURATIONS worth reporting, for example:
- debug mode on in production settings, stack traces shown to users
- CORS allowing any origin together with credentials
- admin, metrics or debug endpoints without authentication
- insecure cookies, disabled TLS verification, disabled CSRF protection
- JWTs without signature verification or expiry
- password hashing with MD5, SHA-1 or no salt
- uploads without type or size checks
- containers running privileged, services exposed publicly without a password
- C/C++ builds that disable protections (-fno-stack-protector, -z execstack, -no-pie)

SECRETS: values shown as *** were masked and are already reported. Report only credentials that
are still visible in the code, such as a password compared in an if statement.

Code lines are numbered "12| code". Use those numbers. Report only what the code shows.

Return one JSON object with exactly these keys:
{
  "entry_points": [{"kind": "http", "name": "GET /api/users", "file": "...", "line": 47,
                    "protected": false, "reason": "no auth middleware"}],
  "auth_mechanisms": ["JWT"],
  "issues": [{
    "vuln_type": "Security misconfiguration", "severity": "CRITICAL|HIGH|MEDIUM|LOW",
    "title": "...", "file": "...", "line": 18, "cwe": "CWE-489", "owasp": "A05:2021",
    "description": "what is wrong, in plain English",
    "attacker_scenario": "how it would be abused",
    "vuln_code": "the exact lines, without line numbers",
    "fix_code": "the corrected lines"
  }]
}
Use null for owasp when no category fits."""


def run_recon_agent(state: PipelineState) -> dict:
    manifest = state.manifest
    limit = settings.context_chars
    code, _ = pack_files(manifest.files, int(limit * 0.8), 1)
    config, _ = pack_files(manifest.configs, int(limit * 0.2), 1)

    prompt = (
        f"Languages: {', '.join(manifest.language_labels)}\n"
        f"Framework: {manifest.framework or 'none detected'}\n\n"
        f"Files:\n{manifest.file_tree}\n\n"
        f"Input sources and dangerous operations in these languages:\n"
        f"{get_registry().taint_guide(manifest.languages)}\n\n"
        f"Source code:\n{''.join(code)}\n\n"
        f"Configuration files:\n{''.join(config) or '(none)'}"
    )
    try:
        surface = extract_object(ask(SYSTEM_PROMPT, prompt))
        issues = [Candidate.from_raw(i) for i in surface.pop("issues", None) or []
                  if isinstance(i, dict)]
    except Exception as exc:
        log.error("recon_failed", scan_id=state.scan_id, error=str(exc)[:300])
        return {"incomplete": True,
                "warnings": ["We couldn't map the project's entry points and settings."]}

    log.info("recon_done", scan_id=state.scan_id, issues=len(issues),
             entry_points=len(surface.get("entry_points") or []))
    return {"attack_surface": json.dumps(surface, indent=1), "recon_findings": issues}
