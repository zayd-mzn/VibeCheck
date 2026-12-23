"""
Finds hardcoded credentials with patterns, and masks them.
Masking runs on all code before it is sent to the AI model and on every reported snippet.
"""
from __future__ import annotations

import re
from pathlib import Path

from app.core.ingestion import FileInfo, ProjectManifest
from app.core.models import Severity
from app.scanners.base import StaticFinding

_NAME = (r"[\w.-]*(?:secret|token|passwd|password|api[_-]?key|access[_-]?key|private[_-]?key"
         r"|auth[_-]?key|encryption[_-]?key)[\w.-]*")

# Every pattern captures the sensitive value in the group `v`.
_KNOWN: list[tuple[str, re.Pattern]] = [
    ("AWS access key", re.compile(r"\b(?P<v>(?:AKIA|ASIA)[A-Z0-9]{16})\b")),
    ("Stripe live key", re.compile(r"\b(?P<v>[sr]k_live_[A-Za-z0-9]{16,})")),
    ("GitHub token", re.compile(r"\b(?P<v>gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{40,})")),
    ("Slack token", re.compile(r"\b(?P<v>xox[abprs]-[A-Za-z0-9-]{10,})")),
    ("Google API key", re.compile(r"\b(?P<v>AIza[0-9A-Za-z_-]{35})")),
    ("AI provider key", re.compile(r"\b(?P<v>sk-(?:ant-|proj-|or-)?[A-Za-z0-9_-]{24,})")),
    ("SendGrid key", re.compile(r"\b(?P<v>SG\.[\w-]{16,}\.[\w-]{16,})")),
    ("Private key", re.compile(
        r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----(?P<v>[\s\S]{40,}?)-----END")),
    ("Database password in a URL", re.compile(
        r"\b[a-z][a-z0-9+]{2,}://[^\s:/@'\"]+:(?P<v>[^\s@/'\"${}<>]{3,})@[\w.-]+", re.I)),
]
# name = "value" in any language (also `name: "value"`, `name => "value"`, #define NAME "value")
_QUOTED = re.compile(
    rf"""(?P<n>\b{_NAME})["']?\]?\s*(?::\s*\w+\s*=|:=|=>|=|:|\s)\s*["'](?P<v>[^"'\s]{{6,}})["']""", re.I)
# NAME=value in .env, INI and properties files
_BARE = re.compile(rf"^(?:export\s+)?(?P<n>{_NAME})\s*=\s*(?P<v>[^\s\"'#]{{6,}})", re.I | re.M)

_PLACEHOLDER = re.compile(
    r"your[_-]|example|placeholder|changeme|change[_-]me|replace|insert|dummy|xxx|\.\.\.|\*\*\*"
    r"|^<.*>$|\$\{|\{\{|^\$|%\(|process\.env|os\.environ|getenv|^(?:true|false|none|null|undefined)$"
    r"|^https?://|^[/.]", re.I)
_TEMPLATE_FILE = re.compile(r"example|sample|template|\.dist$", re.I)


def _is_bare_format(name: str) -> bool:
    return name.startswith(".env") or name.endswith((".env", ".ini", ".cfg", ".conf", ".properties"))


def _matches(text: str, filename: str = ""):
    """Yield (kind, start, end) of each secret value, without overlaps."""
    taken: list[tuple[int, int]] = []

    def fresh(m) -> bool:
        start, end = m.span("v")
        if any(start < e and s < end for s, e in taken):
            return False
        taken.append((start, end))
        return True

    for kind, pattern in _KNOWN:
        for m in pattern.finditer(text):
            if not _PLACEHOLDER.search(m["v"]) and fresh(m):
                yield kind, *m.span("v")
    generic = [_QUOTED, _BARE] if _is_bare_format(filename.lower()) else [_QUOTED]
    for pattern in generic:
        for m in pattern.finditer(text):
            # `password = "password"` is a field name, not a credential
            if m["v"].lower() == m["n"].lower() or _PLACEHOLDER.search(m["v"]):
                continue
            if fresh(m):
                yield "Hardcoded credential", *m.span("v")


def redact(text: str, filename: str = "") -> str:
    """Mask secret values, keeping line numbers intact."""
    for _, start, end in sorted(_matches(text, filename), key=lambda m: -m[1]):
        value = text[start:end]
        masked = value.strip()[:3] + "***" + "\n" * value.count("\n")
        text = text[:start] + masked + text[end:]
    return text


def read_redacted(f: FileInfo) -> str:
    return redact(f.read(), Path(f.rel_path).name)


def scan_secrets(manifest: ProjectManifest) -> list[StaticFinding]:
    findings = []
    for f in [*manifest.files, *manifest.configs]:
        name = Path(f.rel_path).name
        if _TEMPLATE_FILE.search(name):
            continue
        text = f.read()
        lines = redact(text, name).splitlines()
        for kind, start, _ in _matches(text, name):
            line = text.count("\n", 0, start) + 1
            findings.append(StaticFinding(
                tool="secrets",
                rule_id=kind,
                file=f.rel_path,
                line=line,
                message=f"{kind} written directly in a project file. Anyone who can read this "
                        "file or the repository's history can use it.",
                severity=Severity.HIGH,
                code_snippet=lines[line - 1].strip() if line <= len(lines) else "",
                cwe="CWE-798",
                owasp="A07:2021",
            ))
    return findings
