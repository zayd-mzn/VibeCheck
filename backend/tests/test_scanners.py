"""Runs the real Bandit and Flawfinder. Semgrep needs the network, so it is mocked."""
import json

from app.core.ingestion import build_manifest
from app.scanners import static


def test_bandit(project):
    m = build_manifest(project({"app.py": "import os, sys\nos.system('ls ' + sys.argv[1])\n"}))
    assert any(f.file == "app.py" and f.line == 2 and f.cwe == "CWE-78"
               for f in static.run_bandit(m))


def test_flawfinder_covers_c_and_cpp(project):
    code = "#include <string.h>\nvoid f(char *a, char *s) {\n  strcpy(a, s);\n}\n"
    found = static.run_flawfinder(build_manifest(project({"src/a.c": code, "b.cpp": code})))
    assert {(f.file, f.line) for f in found} == {("src/a.c", 3), ("b.cpp", 3)}


def test_scanners_skip_other_languages(project):
    m = build_manifest(project({"a.go": "package main"}))
    assert static.run_bandit(m) == static.run_flawfinder(m) == []


def test_semgrep_uses_packs_for_the_languages_found(project, monkeypatch):
    seen = {}

    def fake_run(cmd, cwd):
        seen["cmd"] = cmd
        return json.dumps({"results": [{
            "check_id": "go.lang.sqli", "path": "main.go", "start": {"line": 2}, "end": {"line": 2},
            "extra": {"message": "SQL", "severity": "ERROR",
                      "metadata": {"cwe": ["CWE-89: SQL Injection"], "owasp": ["A03:2021 - Inj"]}},
        }]})

    monkeypatch.setattr(static, "_run", fake_run)
    (f,) = static.run_semgrep(build_manifest(project({"main.go": "a\nb\nc"})))
    assert "p/golang" in seen["cmd"] and "p/python" not in seen["cmd"]
    assert (f.code_snippet, f.severity, f.cwe, f.owasp) == ("b", "HIGH", "CWE-89", "A03:2021")


def test_a_broken_scanner_becomes_a_warning(project, monkeypatch):
    def broken(_):
        raise RuntimeError("no network")
    monkeypatch.setattr(static, "SCANNERS", {"Semgrep": broken, "Secrets": static.scan_secrets})
    findings, warnings = static.run_static_analysis(build_manifest(project({"a.py": "x=1"})))
    assert findings == [] and "Semgrep" in warnings[0]
