"""State shared by the pipeline steps, and the candidate-finding type they exchange."""
from __future__ import annotations

import operator
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.ingestion import ProjectManifest
from app.core.models import Finding, Severity
from app.scanners.base import StaticFinding


class Candidate(BaseModel):
    """A possible finding, before verification. Tolerates sloppy model output."""
    model_config = ConfigDict(extra="ignore")

    vuln_type: str = "Security issue"
    severity: Severity = Severity.MEDIUM
    title: str = "Untitled finding"
    file: str = "unknown"
    line: int = 0
    description: str = ""
    attacker_scenario: str = ""
    vuln_code: str = ""
    fix_code: str = ""
    chain_components: list[str] = Field(default_factory=list)
    cwe: str | None = None
    owasp: str | None = None

    @field_validator("severity", mode="before")
    @classmethod
    def _severity(cls, v: Any) -> Severity:
        return Severity.parse(v)

    @field_validator("line", mode="before")
    @classmethod
    def _line(cls, v: Any) -> int:
        try:
            return max(0, int(str(v).split("-")[0]))
        except ValueError:
            return 0

    @field_validator("chain_components", mode="before")
    @classmethod
    def _components(cls, v: Any) -> list[str]:
        return [str(x) for x in v] if isinstance(v, list) else []

    @field_validator("title", "file", "vuln_type", "description", "attacker_scenario",
                     "vuln_code", "fix_code", mode="before")
    @classmethod
    def _text(cls, v: Any) -> str:
        return "\n".join(map(str, v)) if isinstance(v, list) else str(v)

    @field_validator("cwe", "owasp", mode="before")
    @classmethod
    def _tag(cls, v: Any) -> str | None:
        return str(v) if v else None

    @classmethod
    def from_raw(cls, raw: dict) -> Candidate:
        return cls(**{k: v for k, v in raw.items() if v is not None})


class PipelineState(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    scan_id: str
    manifest: ProjectManifest
    static_findings: list[StaticFinding] = Field(default_factory=list)

    attack_surface: str = ""
    recon_findings: list[Candidate] = Field(default_factory=list)
    taint_findings: list[Candidate] = Field(default_factory=list)
    chain_findings: list[Candidate] = Field(default_factory=list)
    findings: list[Finding] = Field(default_factory=list)

    # Shown to the user. `incomplete` means detection failed somewhere: no grade is given.
    warnings: Annotated[list[str], operator.add] = Field(default_factory=list)
    incomplete: Annotated[bool, operator.or_] = False
