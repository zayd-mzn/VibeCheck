"""
Ingestion layer — clones a GitHub repo or extracts a ZIP, returns a
ProjectManifest describing file roles, languages, and entry points.
"""
from __future__ import annotations

import os
import re
import shutil
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import structlog
from app.core.config import settings

log = structlog.get_logger()

# Languages we analyse (maps extension → language name)
EXT_LANG: dict[str, str] = {
    ".py": "python",
    ".js": "javascript",
    ".ts": "typescript",
    ".jsx": "javascript",
    ".tsx": "typescript",
    ".mjs": "javascript",
    ".cjs": "javascript",
}

# Files that are likely entry points
ENTRY_PATTERNS = [
    re.compile(r"^(app|main|server|index|wsgi|asgi)\.(py|js|ts|jsx|tsx)$", re.I),
    re.compile(r"^__main__\.py$"),
]

# Directories to skip entirely
SKIP_DIRS = {
    "node_modules", ".git", ".venv", "venv", "__pycache__",
    ".pytest_cache", "dist", "build", ".next", ".nuxt",
    "coverage", ".tox", "migrations",
}

# Non-code extensions to drop
SKIP_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".webp",
    ".woff", ".woff2", ".ttf", ".eot",
    ".mp4", ".mp3", ".wav", ".mov",
    ".zip", ".tar", ".gz", ".rar",
    ".lock",  # package-lock, yarn.lock — huge, no security value
    ".map",   # source maps
}


@dataclass
class FileInfo:
    rel_path: str          # relative to project root
    abs_path: str
    language: str
    size_bytes: int
    is_entry_point: bool


@dataclass
class ProjectManifest:
    root: str                          # absolute path to project root
    files: list[FileInfo] = field(default_factory=list)
    languages: list[str] = field(default_factory=list)
    entry_points: list[str] = field(default_factory=list)
    framework: Optional[str] = None

    @property
    def file_tree(self) -> str:
        lines = []
        for f in self.files:
            lines.append(f.rel_path)
        return "\n".join(lines)

    @property
    def code_files(self) -> list[FileInfo]:
        return self.files


def _detect_framework(files: list[FileInfo], root: str) -> Optional[str]:
    """Heuristic framework detection from file names."""
    rel_paths = {f.rel_path for f in files}

    # Python frameworks
    if any("flask" in Path(root, f).read_text(errors="ignore").lower()
           for f in ["requirements.txt", "Pipfile", "setup.py"]
           if Path(root, f).exists()):
        return "Flask"
    if any("django" in Path(root, f).read_text(errors="ignore").lower()
           for f in ["requirements.txt", "Pipfile", "setup.py"]
           if Path(root, f).exists()):
        return "Django"
    if any("fastapi" in Path(root, f).read_text(errors="ignore").lower()
           for f in ["requirements.txt", "Pipfile", "setup.py"]
           if Path(root, f).exists()):
        return "FastAPI"

    # JS/TS frameworks
    pkg = Path(root, "package.json")
    if pkg.exists():
        content = pkg.read_text(errors="ignore").lower()
        if "next" in content:
            return "Next.js"
        if "express" in content:
            return "Express"
        if "nestjs" in content or "@nestjs" in content:
            return "NestJS"
        if "react" in content:
            return "React"

    return None


def build_manifest(source_dir: str) -> ProjectManifest:
    """Walk source_dir and build a ProjectManifest."""
    root = Path(source_dir)
    files: list[FileInfo] = []
    total_bytes = 0

    for dirpath, dirnames, filenames in os.walk(root):
        # Prune skip dirs in-place
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]

        for fname in filenames:
            fpath = Path(dirpath, fname)
            ext = fpath.suffix.lower()

            if ext in SKIP_EXTS:
                continue

            lang = EXT_LANG.get(ext)
            if not lang:
                continue

            size = fpath.stat().st_size
            total_bytes += size

            rel = str(fpath.relative_to(root))
            is_entry = any(p.match(fname) for p in ENTRY_PATTERNS)

            files.append(FileInfo(
                rel_path=rel,
                abs_path=str(fpath),
                language=lang,
                size_bytes=size,
                is_entry_point=is_entry,
            ))

    languages = sorted(set(f.language for f in files))
    entry_points = [f.rel_path for f in files if f.is_entry_point]
    framework = _detect_framework(files, str(root))

    manifest = ProjectManifest(
        root=str(root),
        files=files,
        languages=languages,
        entry_points=entry_points,
        framework=framework,
    )

    log.info("manifest_built",
             files=len(files),
             languages=languages,
             framework=framework,
             entry_points=entry_points[:5])

    return manifest


# ── GitHub clone ──────────────────────────────────────────────────────────────

def clone_github(url: str, dest: str) -> str:
    """Shallow-clone a public GitHub repo into dest/. Returns the cloned dir."""
    import subprocess

    url = url.strip().rstrip("/")
    if not url.startswith("https://"):
        url = "https://" + url

    # Strip .git suffix for cleanliness
    if url.endswith(".git"):
        url = url[:-4]

    name = url.split("/")[-1] or "repo"
    target = os.path.join(dest, name)

    log.info("cloning_repo", url=url, target=target)
    result = subprocess.run(
        ["git", "clone", "--depth=1", "--single-branch", url, target],
        capture_output=True, text=True, timeout=120,
    )
    if result.returncode != 0:
        raise RuntimeError(f"git clone failed: {result.stderr[:500]}")

    return target


def extract_zip(zip_path: str, dest: str) -> str:
    """Extract a ZIP file into dest/. Returns the extracted root."""
    with zipfile.ZipFile(zip_path, "r") as zf:
        # Safety: reject paths with ..
        for name in zf.namelist():
            if ".." in name or name.startswith("/"):
                raise ValueError(f"Unsafe path in ZIP: {name}")
        zf.extractall(dest)

    # If the ZIP contained a single top-level dir, return that
    entries = [e for e in os.listdir(dest) if not e.startswith(".")]
    if len(entries) == 1 and os.path.isdir(os.path.join(dest, entries[0])):
        return os.path.join(dest, entries[0])
    return dest
