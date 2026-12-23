import os
import zipfile

import pytest

from app.core.errors import ScanError
from app.core.ingestion import _git_env, build_manifest, extract_zip, parse_github_url


@pytest.mark.parametrize("url,expected", [
    ("https://github.com/we45/Vulnerable-Flask-App", ("we45", "Vulnerable-Flask-App")),
    ("github.com/foo/bar.git", ("foo", "bar")),
    ("https://github.com/foo/bar/", ("foo", "bar")),
    ("https://github.com/foo/bar/tree/main/src", ("foo", "bar")),
    ("https://www.github.com/foo/bar?tab=readme", ("foo", "bar")),
])
def test_parse_github_url_ok(url, expected):
    assert parse_github_url(url) == expected


@pytest.mark.parametrize("url", [
    "",
    "http://169.254.169.254/latest/meta-data",
    "https://evil.com/github.com/foo/bar",
    "https://github.com.evil.com/foo/bar",
    "https://user:pw@github.com/foo/bar",
    "file:///etc/passwd",
    "git@github.com:foo/bar.git",
    "https://github.com/foo",
    "https://github.com/foo/--upload-pack=x",
    "https://github.com/foo/..",
])
def test_parse_github_url_rejects(url):
    with pytest.raises(ScanError):
        parse_github_url(url)


def _zip(entries: dict[str, bytes], tmp_path):
    p = tmp_path / "x.zip"
    with zipfile.ZipFile(p, "w") as zf:
        for name, data in entries.items():
            zf.writestr(name, data)
    return str(p)


def test_extract_zip_ok(tmp_path):
    z = _zip({"proj/app.py": b"print(1)"}, tmp_path)
    dest = tmp_path / "out"
    dest.mkdir()
    root = extract_zip(z, str(dest))
    assert root.endswith("proj")
    assert os.path.exists(os.path.join(root, "app.py"))


@pytest.mark.parametrize("name", ["../evil.py", "/abs/evil.py", "a/../../evil.py"])
def test_extract_zip_rejects_traversal(tmp_path, name):
    z = _zip({name: b"x"}, tmp_path)
    dest = tmp_path / "out"
    dest.mkdir()
    with pytest.raises(ScanError):
        extract_zip(z, str(dest))


def test_extract_zip_rejects_bomb(tmp_path, monkeypatch):
    from app.core import ingestion
    monkeypatch.setattr(ingestion.settings, "max_unzipped_mb", 1)
    z = _zip({"big.py": b"0" * (2 * 1024 * 1024)}, tmp_path)
    dest = tmp_path / "out"
    dest.mkdir()
    with pytest.raises(ScanError):
        extract_zip(z, str(dest))


def test_manifest_skips_symlinks(tmp_path):
    (tmp_path / "real.py").write_text("x = 1")
    os.symlink("/etc/passwd", tmp_path / "link.py")
    m = build_manifest(str(tmp_path))
    assert [f.rel_path for f in m.files] == ["real.py"]


def test_damaged_zip_has_a_friendly_error(tmp_path):
    (tmp_path / "bad.zip").write_bytes(b"PK nope")
    with pytest.raises(ScanError):
        extract_zip(str(tmp_path / "bad.zip"), str(tmp_path))


def test_file_limit_keeps_the_important_files(project, monkeypatch):
    from app.core import ingestion
    monkeypatch.setattr(ingestion.settings, "max_files", 1)
    m = build_manifest(project({"tests/test_a.py": "", "main.py": "", "zeta/other.py": ""}))
    assert [f.rel_path for f in m.files] == ["main.py"]
    assert m.skipped_files == 2


def test_skips_dependencies_and_collects_configs(project):
    m = build_manifest(project({
        "a.js": "", "node_modules/x/i.js": "", "a.min.js": "", ".env": "A=1",
        "package-lock.json": "{}", "docker-compose.yml": "",
    }))
    assert [f.rel_path for f in m.files] == ["a.js"]
    assert sorted(f.rel_path for f in m.configs) == [".env", "docker-compose.yml"]


def test_find_never_leaves_the_project(project):
    m = build_manifest(project({"src/a.py": "", "src/b.py": "", "lib/b.py": ""}))
    assert m.find("/etc/passwd") is None
    assert m.find("../../etc/passwd") is None
    assert m.find("a.py").rel_path == "src/a.py"
    assert m.find("b.py") is None   # ambiguous


def test_token_is_only_sent_to_github():
    env = _git_env("ghp_tok")
    keys = [v for k, v in env.items() if k.startswith("GIT_CONFIG_KEY_")]
    assert "http.https://github.com/.extraHeader" in keys
    assert "ghp_tok" not in " ".join(env.values())
    assert not any("extraHeader" in v for v in _git_env("").values())
