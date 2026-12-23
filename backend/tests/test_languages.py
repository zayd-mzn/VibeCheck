import re

import pytest

from app.core.ingestion import build_manifest
from app.core.languages import get_registry


def test_registry_is_consistent():
    reg = get_registry()
    extensions = [e for lang in reg.languages.values() for e in lang.extensions]
    assert len(extensions) == len(set(extensions)), "an extension belongs to two languages"
    for lang in reg.languages.values():
        assert lang.label and lang.sources and lang.sinks
        assert all(re.fullmatch(r"\.[a-z+]+", e) for e in lang.extensions)
        assert all(re.fullmatch(r"p/[a-z-]+", p) for p in lang.semgrep)


@pytest.mark.parametrize("files,languages", [
    ({"main.c": "", "util.h": ""}, ["c"]),
    ({"main.cpp": "", "util.h": ""}, ["cpp"]),
    ({"a.c": "", "b.cc": "", "x.hpp": ""}, ["c", "cpp"]),
    ({"Main.JAVA": ""}, ["java"]),
])
def test_detects_languages(project, files, languages):
    assert build_manifest(project(files)).languages == languages


@pytest.mark.parametrize("files,framework", [
    ({"requirements.txt": "Flask==3", "app.py": ""}, "Flask"),
    ({"web/package.json": '{"dependencies": {"next": "15"}}', "web/a.ts": ""}, "Next.js"),
    ({"CMakeLists.txt": "find_package(Qt6 REQUIRED)", "main.cpp": ""}, "Qt"),
    ({"main.c": ""}, None),
])
def test_detects_framework(project, files, framework):
    assert build_manifest(project(files)).framework == framework


def test_guide_only_covers_present_languages():
    guide = get_registry().taint_guide(["c"])
    assert "strcpy" in guide and "Flask" not in guide
