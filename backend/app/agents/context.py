"""Packs project files into prompt-sized batches: numbered lines, secrets masked."""
from __future__ import annotations

from app.core.ingestion import FileInfo, ProjectManifest
from app.scanners.secrets import read_redacted


def _numbered(text: str, first: int = 1) -> list[str]:
    return [f"{i}| {line}\n" for i, line in enumerate(text.splitlines(), first)]


def pack_files(files: list[FileInfo], limit: int, max_batches: int) -> tuple[list[str], int]:
    """
    Split files into at most `max_batches` strings of about `limit` characters.
    A file larger than the space left continues in the next batch.
    Returns (batches, number of files that did not fully fit).
    """
    batches: list[str] = []
    current: list[str] = []
    used = 0

    for index, f in enumerate(files):
        header = f"\n=== {f.rel_path} ===\n"
        pending_header = True
        for line in _numbered(read_redacted(f)):
            line = line[:2000]   # minified one-liners
            cost = len(line) + (len(header) if pending_header else 0)
            if used + cost > limit and current:
                batches.append("".join(current))
                if len(batches) == max_batches:
                    return batches, len(files) - index
                current, used, pending_header = [], 0, True
                cost = len(line) + len(header)
            if pending_header:
                current.append(header)
                pending_header = False
            current.append(line)
            used += cost
    if current:
        batches.append("".join(current))
    return batches, 0


def lines_around(manifest: ProjectManifest, path: str, line: int, radius: int = 30) -> str:
    """Numbered code around a line, only ever from files inside the project."""
    f = manifest.find(path)
    if not f:
        return "(file not found in the project)"
    numbered = _numbered(read_redacted(f))
    start = max(0, min(line, len(numbered)) - radius - 1)
    return "".join(numbered[start:start + 2 * radius + 1])[:12_000]
