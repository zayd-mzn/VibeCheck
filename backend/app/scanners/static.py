"""
Static scanners. Semgrep covers every language that has a rule pack, Bandit adds Python,
Flawfinder adds C and C++, and the secrets scanner covers all files.
"""
from __future__ import annotations

import csv
import io
import json
import re
import subprocess
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import structlog

from app.core.config import settings
from app.core.ingestion import ProjectManifest
from app.core.languages import get_registry
from app.core.models import Severity
from app.scanners.base import StaticFinding
from app.scanners.secrets import scan_secrets

log = structlog.get_logger()

_SEMGREP_SEVERITY = {"ERROR": Severity.HIGH, "WARNING": Severity.MEDIUM, "INFO": Severity.LOW}


def _first_match(pattern: str, value) -> str | None:
    """First regex match in a string or list of strings, e.g. 'CWE-89' in 'CWE-89: SQL...'."""
    m = re.search(pattern, " ".join(map(str, value)) if isinstance(value, list) else str(value or ""))
    return m.group(0) if m else None


def _run(cmd: list[str], cwd: str) -> str:
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd,
                            timeout=settings.scanner_timeout)
    if not result.stdout.strip():
        raise RuntimeError(result.stderr.strip()[-300:] or f"exit code {result.returncode}")
    return result.stdout


def _paths(manifest: ProjectManifest, *languages: str) -> list[str]:
    # "./" stops a file called "-x.py" from being read as an option
    return [f"./{f.rel_path}" for f in manifest.files if f.language in languages]


def run_semgrep(manifest: ProjectManifest) -> list[StaticFinding]:
    configs = [arg for pack in get_registry().semgrep_packs(manifest.languages)
               for arg in ("--config", pack)]
    data = json.loads(_run(
        ["semgrep", "scan", *configs, "--json", "--quiet", "--metrics=off",
         "--disable-version-check", "--timeout", "10", "--max-target-bytes", "1000000", "."],
        cwd=manifest.root,
    ))
    findings = []
    for r in data.get("results", []):
        extra = r.get("extra", {})
        meta = extra.get("metadata", {})
        severity = str(extra.get("severity", "")).upper()
        source = manifest.find(r["path"])
        if not source:
            continue
        line = r["start"]["line"]
        code = source.read().splitlines()[line - 1:min(r["end"]["line"], line + 9)]
        findings.append(StaticFinding(
            tool="semgrep",
            rule_id=r.get("check_id", "").rsplit(".", 1)[-1],
            file=source.rel_path,
            line=line,
            message=extra.get("message", ""),
            severity=_SEMGREP_SEVERITY.get(severity) or Severity.parse(severity),
            code_snippet="\n".join(code),
            cwe=_first_match(r"CWE-\d+", meta.get("cwe")),
            owasp=_first_match(r"A\d{2}:2021", meta.get("owasp")),
        ))
    return findings


def run_bandit(manifest: ProjectManifest) -> list[StaticFinding]:
    files = _paths(manifest, "python")
    if not files:
        return []
    data = json.loads(_run(["bandit", "-f", "json", "-q", *files], cwd=manifest.root))
    return [
        StaticFinding(
            tool="bandit",
            rule_id=r.get("test_name", r.get("test_id", "")),
            file=str(Path(r["filename"])),
            line=r.get("line_number", 0),
            message=r.get("issue_text", ""),
            severity=Severity.parse(r.get("issue_severity")),
            code_snippet=re.sub(r"^\d+ ?", "", r.get("code", ""), flags=re.M).rstrip(),
            cwe=f"CWE-{r['issue_cwe']['id']}" if r.get("issue_cwe", {}).get("id") else None,
        )
        for r in data.get("results", [])
    ]


def run_flawfinder(manifest: ProjectManifest) -> list[StaticFinding]:
    files = _paths(manifest, "c", "cpp")
    if not files:
        return []
    output = _run(["flawfinder", "--csv", "--minlevel=3", *files], cwd=manifest.root)
    return [
        StaticFinding(
            tool="flawfinder",
            rule_id=row["Name"],
            file=str(Path(row["File"])),
            line=int(row["Line"]),
            message=f"{row['Warning']} {row['Suggestion']}".strip(),
            severity=Severity.HIGH if int(row["Level"]) >= 4 else Severity.MEDIUM,
            code_snippet=row["Context"].strip(),
            cwe=_first_match(r"CWE-\d+", row["CWEs"]),
        )
        for row in csv.DictReader(io.StringIO(output))
    ]


SCANNERS: dict[str, Callable[[ProjectManifest], list[StaticFinding]]] = {
    "Secrets": scan_secrets,
    "Semgrep": run_semgrep,
    "Bandit": run_bandit,
    "Flawfinder": run_flawfinder,
}


def run_static_analysis(manifest: ProjectManifest) -> tuple[list[StaticFinding], list[str]]:
    """Run every scanner in parallel. Returns (findings, warnings)."""
    findings: list[StaticFinding] = []
    warnings: list[str] = []
    with ThreadPoolExecutor(max_workers=len(SCANNERS)) as pool:
        futures = {name: pool.submit(fn, manifest) for name, fn in SCANNERS.items()}
        for name, future in futures.items():
            try:
                found = future.result()
                findings.extend(found)
                log.info("scanner_done", scanner=name, findings=len(found))
            except Exception as exc:
                log.warning("scanner_failed", scanner=name, error=str(exc)[:300])
                warnings.append(f"The {name} scanner did not finish, so its checks are missing.")
    return findings, warnings
