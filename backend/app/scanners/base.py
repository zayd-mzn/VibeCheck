"""Common shape for results from every static scanner."""
from __future__ import annotations

from dataclasses import dataclass

from app.core.models import Severity


@dataclass
class StaticFinding:
    tool: str
    rule_id: str
    file: str
    line: int
    message: str
    severity: Severity
    code_snippet: str
    cwe: str | None = None
    owasp: str | None = None
