"""
Ingestion: fetches a project (GitHub clone or ZIP) and describes it as a ProjectManifest.
What counts as source code is defined in app/data/languages.toml.
"""
from __future__ import annotations

import base64
import os
import re
import stat
import subprocess
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import structlog

from app.core.config import settings
from app.core.errors import ScanError
from app.core.languages import get_registry

log = structlog.get_logger()

_MAX_CONFIG_BYTES = 100_000
_MB = 1024 * 1024


@dataclass
class FileInfo:
    rel_path: str
    abs_path: str
    language: str          # language id, or "config"
    size_bytes: int = 0
    is_entry_point: bool = False

    def read(self) -> str:
        return Path(self.abs_path).read_text(encoding="utf-8", errors="ignore")


@dataclass
class ProjectManifest:
    root: str
    files: list[FileInfo] = field(default_factory=list)      # source code, most relevant first
    configs: list[FileInfo] = field(default_factory=list)    # .env, YAML, Dockerfiles, ...
    languages: list[str] = field(default_factory=list)       # language ids
    framework: str | None = None
    skipped_files: int = 0                                   # over the MAX_FILES limit

    @property
    def file_tree(self) -> str:
        return "\n".join(f.rel_path for f in self.files)

    @property
    def language_labels(self) -> list[str]:
        return get_registry().labels(self.languages)

    def find(self, path: str) -> FileInfo | None:
        """Look up a scanned file. Paths outside the project can never match."""
        everything = [*self.files, *self.configs]
        wanted = str(path).strip().removeprefix("./")
        for f in everything:
            if f.rel_path == wanted:
                return f
        matches = [f for f in everything if Path(f.rel_path).name == Path(wanted).name]
        return matches[0] if len(matches) == 1 else None


# ── Manifest ─────────────────────────────────────────────────────────────────

def _is_config(name: str) -> bool:
    reg = get_registry()
    return (name in reg.config_files
            or name.startswith(".env")
            or name.lower().endswith(reg.config_extensions))


def _priority(f: FileInfo) -> tuple:
    """Entry points first, then security-relevant names; tests and docs last."""
    reg = get_registry()
    parts = [p.lower() for p in Path(f.rel_path).parts]
    words = {w for p in parts for w in re.split(r"[^a-z0-9]+", p)}
    return (
        bool(words & reg.low_priority_keywords),
        not f.is_entry_point,
        not any(k in parts[-1] for k in reg.priority_keywords),
        len(parts),
        f.size_bytes,
        f.rel_path,
    )


def _detect_framework(markers: dict[str, list[Path]]) -> str | None:
    """First framework whose marker file, at any depth, contains its signature."""
    contents = {
        name: [p.read_text(encoding="utf-8", errors="ignore").lower() for p in paths]
        for name, paths in markers.items()
    }
    for fw in get_registry().frameworks:
        texts = [t for name in fw.files for t in contents.get(name, [])]
        if any(signature in text for text in texts for signature in fw.contains):
            return fw.name
    return None


def build_manifest(source_dir: str) -> ProjectManifest:
    reg = get_registry()
    root = Path(source_dir)
    files: list[FileInfo] = []
    configs: list[FileInfo] = []
    markers: dict[str, list[Path]] = {}

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames
                             if d not in reg.skip_dirs and not d.startswith("."))
        for name in sorted(filenames):
            path = Path(dirpath, name)
            if path.is_symlink() or not path.is_file():   # links could point outside the project
                continue
            if name in reg.marker_files:
                markers.setdefault(name, []).append(path)
            lower = name.lower()
            if name in reg.skip_files or lower.endswith(reg.skip_suffixes):
                continue

            size = path.stat().st_size
            info = FileInfo(
                rel_path=path.relative_to(root).as_posix(), abs_path=str(path),
                language=reg.by_extension.get(path.suffix.lower(), ""),
                size_bytes=size, is_entry_point=lower in reg.entry_files,
            )
            if info.language:
                files.append(info)
            elif _is_config(name) and size <= _MAX_CONFIG_BYTES:
                info.language = "config"
                configs.append(info)

    # A .h file belongs to C++ when the project contains C++ sources.
    if any(f.language == "cpp" for f in files):
        for f in files:
            if f.rel_path.lower().endswith(".h"):
                f.language = "cpp"

    files.sort(key=_priority)
    kept = files[:settings.max_files]
    manifest = ProjectManifest(
        root=str(root),
        files=kept,
        configs=configs[:settings.max_files],
        languages=sorted({f.language for f in kept}),
        framework=_detect_framework(markers),
        skipped_files=len(files) - len(kept),
    )
    log.info("manifest_built", files=len(kept), skipped=manifest.skipped_files,
             languages=manifest.languages, framework=manifest.framework)
    return manifest


# ── GitHub ───────────────────────────────────────────────────────────────────

_GITHUB_URL_RE = re.compile(
    r"^(?:https://)?(?:www\.)?github\.com/"
    r"(?P<owner>[A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))/"
    r"(?P<repo>[A-Za-z0-9._-]{1,100}?)(?:\.git)?"
    r"(?:/(?:tree|blob)/[^?#\s]*)?/?(?:[?#].*)?$"
)


def parse_github_url(url: str) -> tuple[str, str]:
    """Return (owner, repo). Only plain https github.com URLs are accepted."""
    m = _GITHUB_URL_RE.match((url or "").strip())
    if not m or m.group("repo") in {".", ".."}:
        raise ScanError("Please enter a GitHub repository link, "
                        "like https://github.com/owner/repo")
    return m.group("owner"), m.group("repo")


def _dir_size(path: str) -> int:
    total = 0
    for dirpath, dirnames, filenames in os.walk(path):
        if ".git" in dirnames:
            dirnames.remove(".git")
        total += sum(os.lstat(os.path.join(dirpath, f)).st_size for f in filenames)
    return total


def _git_env(token: str) -> dict[str, str]:
    """Git settings passed by environment, so a token never reaches disk or `ps`."""
    config = {
        "protocol.allow": "never",
        "protocol.https.allow": "always",
        "core.symlinks": "false",
        "core.hooksPath": "/dev/null",
    }
    if token:
        basic = base64.b64encode(f"x-access-token:{token}".encode()).decode()
        config["http.https://github.com/.extraHeader"] = f"Authorization: Basic {basic}"
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_COUNT": str(len(config))}
    for i, (key, value) in enumerate(config.items()):
        env[f"GIT_CONFIG_KEY_{i}"] = key
        env[f"GIT_CONFIG_VALUE_{i}"] = value
    return env


def clone_github(url: str, dest: str, token: str = "") -> str:
    """Shallow-clone a GitHub repository into dest and return its path."""
    owner, repo = parse_github_url(url)
    target = os.path.join(dest, "repo")
    log.info("cloning_repo", repo=f"{owner}/{repo}", private=bool(token))
    try:
        result = subprocess.run(
            ["git", "clone", "--depth=1", "--single-branch", "--no-tags", "--",
             f"https://github.com/{owner}/{repo}", target],
            capture_output=True, text=True, timeout=settings.clone_timeout, env=_git_env(token),
        )
    except subprocess.TimeoutExpired:
        raise ScanError("Downloading the repository took too long. Try uploading a ZIP instead.")
    if result.returncode != 0:
        log.warning("clone_failed", repo=f"{owner}/{repo}", stderr=result.stderr[:300])
        raise ScanError(
            "GitHub refused that token for this repository. Check that it can read the contents."
            if token else
            "We couldn't open that repository. Check the link, or add a token if it is private."
        )

    size_mb = _dir_size(target) / _MB
    if size_mb > settings.max_repo_size_mb:
        raise ScanError(f"This repository is {size_mb:.0f} MB. "
                        f"The limit is {settings.max_repo_size_mb} MB.")
    return target


# ── ZIP ──────────────────────────────────────────────────────────────────────

def extract_zip(zip_path: str, dest: str) -> str:
    """Safely extract a ZIP into dest and return the project root."""
    dest_real = os.path.realpath(dest)
    try:
        with zipfile.ZipFile(zip_path) as zf:
            infos = zf.infolist()
            if len(infos) > settings.max_zip_entries:
                raise ScanError("This ZIP contains too many files.")
            if sum(i.file_size for i in infos) > settings.max_unzipped_mb * _MB:
                raise ScanError(f"This ZIP expands to more than {settings.max_unzipped_mb} MB.")
            for info in infos:
                if stat.S_ISLNK(info.external_attr >> 16):
                    continue
                target = os.path.realpath(os.path.join(dest_real, info.filename))
                if os.path.commonpath([dest_real, target]) != dest_real:
                    raise ScanError("This ZIP contains unsafe file paths.")
                zf.extract(info, dest_real)
    except (zipfile.BadZipFile, NotImplementedError, RuntimeError) as exc:
        raise ScanError("We couldn't read this ZIP. "
                        "It may be damaged or password protected.") from exc

    entries = [e for e in os.listdir(dest) if e != "__MACOSX" and not e.startswith(".")]
    if len(entries) == 1 and os.path.isdir(os.path.join(dest, entries[0])):
        return os.path.join(dest, entries[0])
    return dest
