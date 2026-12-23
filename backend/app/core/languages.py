"""Typed access to the language registry in app/data/languages.toml."""
from __future__ import annotations

import tomllib
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

_REGISTRY = Path(__file__).resolve().parent.parent / "data" / "languages.toml"


@dataclass(frozen=True)
class Language:
    id: str
    label: str
    extensions: tuple[str, ...]
    sources: str
    sinks: str
    semgrep: tuple[str, ...] = ()
    entry: tuple[str, ...] = ()


@dataclass(frozen=True)
class Framework:
    name: str
    files: tuple[str, ...]
    contains: tuple[str, ...]


@dataclass(frozen=True)
class Registry:
    languages: dict[str, Language]
    frameworks: tuple[Framework, ...]
    by_extension: dict[str, str]
    entry_files: frozenset[str]
    marker_files: frozenset[str]
    skip_dirs: frozenset[str]
    skip_suffixes: tuple[str, ...]
    skip_files: frozenset[str]
    config_files: frozenset[str]
    config_extensions: tuple[str, ...]
    base_semgrep: tuple[str, ...]
    priority_keywords: tuple[str, ...]
    low_priority_keywords: frozenset[str]

    def labels(self, ids) -> list[str]:
        return [self.languages[i].label if i in self.languages else i for i in ids]

    def semgrep_packs(self, ids) -> list[str]:
        packs = [*self.base_semgrep]
        for i in ids:
            packs.extend(self.languages[i].semgrep)
        return list(dict.fromkeys(packs))

    def taint_guide(self, ids) -> str:
        """Sources and sinks for just the languages present in a project."""
        return "\n\n".join(
            f"{lang.label}\n  Sources: {lang.sources}\n  Sinks: {lang.sinks}"
            for lang in (self.languages[i] for i in ids)
        )


@lru_cache(maxsize=1)
def get_registry() -> Registry:
    raw = tomllib.loads(_REGISTRY.read_text(encoding="utf-8"))
    scan = raw["scan"]

    languages = {
        lang_id: Language(
            id=lang_id,
            label=spec["label"],
            extensions=tuple(spec["extensions"]),
            sources=spec["sources"],
            sinks=spec["sinks"],
            semgrep=tuple(spec.get("semgrep", ())),
            entry=tuple(spec.get("entry", ())),
        )
        for lang_id, spec in raw["languages"].items()
    }
    frameworks = tuple(
        Framework(
            name=f["name"],
            files=(f["file"],) if isinstance(f["file"], str) else tuple(f["file"]),
            contains=tuple(text.lower() for text in f["contains"]),
        )
        for f in raw["frameworks"]
    )
    return Registry(
        languages=languages,
        frameworks=frameworks,
        by_extension={e: lang.id for lang in languages.values() for e in lang.extensions},
        entry_files=frozenset(n.lower() for lang in languages.values() for n in lang.entry),
        marker_files=frozenset(n for f in frameworks for n in f.files),
        skip_dirs=frozenset(scan["skip_dirs"]),
        skip_suffixes=tuple(scan["skip_suffixes"]),
        skip_files=frozenset(scan["skip_files"]),
        config_files=frozenset(scan["config_files"]),
        config_extensions=tuple(scan["config_extensions"]),
        base_semgrep=tuple(scan["semgrep"]),
        priority_keywords=tuple(scan["priority_keywords"]),
        low_priority_keywords=frozenset(scan["low_priority_keywords"]),
    )
