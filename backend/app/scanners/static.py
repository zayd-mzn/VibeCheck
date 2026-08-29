"""
Static scanner — runs Semgrep and Bandit in parallel, returns raw findings.
These become inputs to the agent pipeline, not the final output.
"""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import structlog
from app.core.config import settings
from app.core.ingestion import ProjectManifest

log = structlog.get_logger()


@dataclass
class StaticFinding:
    tool: str          # "semgrep" | "bandit"
    rule_id: str
    file: str
    line: int
    message: str
    severity: str      # as reported by the tool (may differ from our model)
    code_snippet: str


def run_semgrep(manifest: ProjectManifest) -> list[StaticFinding]:
    """Run Semgrep with the auto ruleset on the project root."""
    try:
        result = subprocess.run(
            [
                "semgrep", "scan",
                "--config=auto",
                "--json",
                "--timeout", str(settings.semgrep_timeout),
                "--max-target-bytes", "1000000",
                "--quiet",
                manifest.root,
            ],
            capture_output=True, text=True,
            timeout=settings.semgrep_timeout + 30,
        )
        data = json.loads(result.stdout or "{}")
        findings: list[StaticFinding] = []

        for r in data.get("results", []):
            rel = str(Path(r["path"]).relative_to(manifest.root))
            findings.append(StaticFinding(
                tool="semgrep",
                rule_id=r.get("check_id", ""),
                file=rel,
                line=r["start"]["line"],
                message=r.get("extra", {}).get("message", ""),
                severity=r.get("extra", {}).get("severity", "WARNING"),
                code_snippet=r.get("extra", {}).get("lines", ""),
            ))

        log.info("semgrep_done", findings=len(findings))
        return findings

    except Exception as exc:
        log.warning("semgrep_failed", error=str(exc))
        return []


def run_bandit(manifest: ProjectManifest) -> list[StaticFinding]:
    """Run Bandit on Python files."""
    python_files = [f.abs_path for f in manifest.files if f.language == "python"]
    if not python_files:
        return []

    try:
        result = subprocess.run(
            ["bandit", "-r", "-f", "json", "-q", manifest.root],
            capture_output=True, text=True,
            timeout=60,
        )
        data = json.loads(result.stdout or "{}")
        findings: list[StaticFinding] = []

        for r in data.get("results", []):
            rel = str(Path(r["filename"]).relative_to(manifest.root))
            findings.append(StaticFinding(
                tool="bandit",
                rule_id=r.get("test_id", ""),
                file=rel,
                line=r.get("line_number", 0),
                message=r.get("issue_text", ""),
                severity=r.get("issue_severity", "MEDIUM"),
                code_snippet=r.get("code", ""),
            ))

        log.info("bandit_done", findings=len(findings))
        return findings

    except Exception as exc:
        log.warning("bandit_failed", error=str(exc))
        return []


def run_static_analysis(manifest: ProjectManifest) -> list[StaticFinding]:
    """Run all static scanners and merge results."""
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=2) as pool:
        semgrep_future = pool.submit(run_semgrep, manifest)
        bandit_future = pool.submit(run_bandit, manifest)

        semgrep_findings = semgrep_future.result()
        bandit_findings = bandit_future.result()

    all_findings = semgrep_findings + bandit_findings

    # Deduplicate by (file, line, rule)
    seen: set[tuple] = set()
    deduped: list[StaticFinding] = []
    for f in all_findings:
        key = (f.file, f.line, f.rule_id)
        if key not in seen:
            seen.add(key)
            deduped.append(f)

    log.info("static_analysis_done", total=len(deduped))
    return deduped


def format_static_findings_for_agent(findings: list[StaticFinding]) -> str:
    """Render static findings as a concise text block for agent context."""
    if not findings:
        return "No static analysis findings."

    lines = [f"Static analysis found {len(findings)} findings:\n"]
    for i, f in enumerate(findings[:60], 1):  # cap at 60 to avoid context overflow
        lines.append(
            f"[{i}] [{f.tool.upper()}] {f.rule_id} — {f.file}:{f.line}\n"
            f"    {f.message}\n"
            f"    Code: {f.code_snippet[:120].strip()}\n"
        )
    return "\n".join(lines)
