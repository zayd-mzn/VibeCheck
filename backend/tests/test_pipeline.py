"""Runs the whole graph with a scripted model."""
import json

import pytest

from app.agents import chain, recon, report, taint, verify
from app.agents.context import lines_around, pack_files
from app.agents.pipeline import STEPS, run_pipeline
from app.core.errors import ScanError
from app.core.ingestion import build_manifest
from app.core.models import Severity
from app.scanners.base import StaticFinding

RECON = {"entry_points": [{"name": "argv"}], "auth_mechanisms": [], "issues": []}
FLAW = {"vuln_type": "Buffer overflow", "severity": "critical", "cwe": "CWE-787", "owasp": None,
        "title": "strcpy", "description": "d", "attacker_scenario": "s", "file": "./main.c",
        "line": "3", "vuln_code": "strcpy(b, argv[1]);", "fix_code": None}


@pytest.fixture()
def run(project, monkeypatch):
    """run(taint=..., static=...) -> (ScanResult, statuses). An Exception value makes a step fail."""
    def _run(static=(), **replies):
        script = {"recon": RECON, "taint": [FLAW], "chain": [], "report": [],
                  "verify": [{"id": "0", "verdict": "keep", "confidence": "confirmed",
                              "fix_code": "strlcpy(b, argv[1], sizeof b);"}], **replies}
        for name, module in {"recon": recon, "taint": taint, "chain": chain,
                             "verify": verify, "report": report}.items():
            def ask(system, user, reply=script[name]):
                if isinstance(reply, Exception):
                    raise reply
                return json.dumps(reply)
            monkeypatch.setattr(module, "ask", ask)
        root = project({"main.c": "int main(int c, char **argv) {\n char b[8];\n"
                                  " strcpy(b, argv[1]);\n}\n"})
        statuses = []
        result = run_pipeline("id", build_manifest(root), list(static), "r",
                              lambda status, line: statuses.append(status))
        return result, statuses
    return _run


def _static(line, cwe, tool="flawfinder"):
    return StaticFinding(tool=tool, rule_id="strcpy", file="main.c", line=line, message="Copy. More",
                         severity=Severity.HIGH, code_snippet="x", cwe=cwe)


def test_happy_path(run):
    result, statuses = run()
    (f,) = result.findings
    assert (f.file, f.line, f.severity, f.confidence) == ("main.c", 3, "CRITICAL", "Confirmed")
    assert f.cwe == "CWE-787"
    assert f.fix_code.startswith("strlcpy")
    assert result.languages == ["C"] and result.grade == "D" and not result.warnings
    assert statuses == [status for _, status, _ in STEPS.values()]


def test_clean_project_gets_an_a(run):
    result, _ = run(taint=[])
    assert (result.grade, result.findings) == ("A", [])


def test_failed_model_is_an_error_not_an_a(run):
    with pytest.raises(ScanError, match="API key"):
        run(recon=RuntimeError("401 invalid api key"), taint=RuntimeError("401 invalid api key"))


@pytest.mark.parametrize("step", ["recon", "taint", "chain"])
def test_partial_failure_withholds_the_grade(run, step):
    result, _ = run(**{step: RuntimeError("boom")}, static=[_static(3, "CWE-120")])
    assert result.grade is None and result.warnings


def test_static_findings_reach_the_report_once(run):
    keep = [{"id": str(i), "verdict": "keep"} for i in range(5)]
    static = [_static(3, "CWE-120"), _static(3, "CWE-78"), _static(3, "CWE-78", "semgrep")]
    result, _ = run(static=static, verify=keep)
    # CWE-120 repeats the model's overflow; the two CWE-78 hits are one flaw
    assert sorted(f.cwe for f in result.findings) == ["CWE-78", "CWE-787"]


def test_corrected_lines_reveal_repeats(run):
    other = {**FLAW, "line": 40}
    keep = [{"id": "0", "verdict": "keep", "line": 3}, {"id": "1", "verdict": "keep", "line": 3}]
    result, _ = run(taint=[FLAW, other], verify=keep)
    assert len(result.findings) == 1


@pytest.mark.parametrize("other,kept", [
    ({"cwe": "CWE-134", "line": 4}, 1),                               # next line: believable
    ({"cwe": "CWE-134", "line": 40}, 2),                              # far away: not a duplicate
    ({"cwe": "CWE-134", "line": 4, "chain_components": ["a"]}, 2),    # part of a chain
])
def test_duplicate_claims_are_checked(run, other, kept):
    verdicts = [{"id": "0", "verdict": "keep", "duplicate_of": "1"}, {"id": "1", "verdict": "keep"}]
    result, _ = run(taint=[FLAW, {**FLAW, **other}], verify=verdicts)
    assert len(result.findings) == kept


def test_mutual_duplicates_keep_both(run):
    verdicts = [{"id": "0", "duplicate_of": "1"}, {"id": "1", "duplicate_of": "0"}]
    result, _ = run(taint=[FLAW, {**FLAW, "cwe": "CWE-134"}], verify=verdicts)
    assert len(result.findings) == 2


def test_discarded_and_unverified(run):
    result, _ = run(verify=[{"id": "0", "verdict": "discard"}])
    assert result.findings == []
    result, _ = run(verify=RuntimeError("boom"))
    assert result.findings[0].confidence == "Possible" and result.warnings


def test_packing_splits_large_files_and_counts_leftovers(project):
    m = build_manifest(project({"a.c": "int x;\n" * 100, "b.c": "int y;\n" * 100}))
    batches, unread = pack_files(m.files, limit=600, max_batches=10)
    assert unread == 0 and len(batches) > 2
    assert all(b.lstrip().startswith("===") for b in batches)
    assert "100| int y;" in batches[-1]
    batches, unread = pack_files(m.files, limit=600, max_batches=1)
    assert len(batches) == 1 and unread == 2


def test_context_cannot_read_outside_the_project(project):
    m = build_manifest(project({"a.c": "int x;"}))
    assert "root:" not in lines_around(m, "../../../../etc/passwd", 1)
    assert "1| int x;" in lines_around(m, "a.c", 999)
