"""Turns a list of findings into a 0-100 risk score and a letter grade."""
from __future__ import annotations

from app.core.config import settings
from app.core.models import Finding, Severity


def summarize(findings: list[Finding]) -> dict[str, int]:
    summary = {s.value: 0 for s in Severity}
    for f in findings:
        summary[f.severity.value] += 1
    return summary


def compute_grade(findings: list[Finding]) -> tuple[int, str]:
    raw = sum(settings.severity_weights.get(f.severity.value, 0) for f in findings)
    score = min(100, raw)
    for letter, limit in sorted(settings.grade_limits.items(), key=lambda kv: kv[1]):
        if score <= limit:
            return score, letter
    return score, "F"
