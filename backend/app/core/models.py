"""Types shared by the API, the worker and the agents."""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class Severity(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"

    @property
    def rank(self) -> int:
        return list(Severity).index(self)

    @classmethod
    def parse(cls, value) -> Severity:
        try:
            return cls(str(value).strip().upper())
        except ValueError:
            return cls.MEDIUM


class Confidence(str, Enum):
    CONFIRMED = "Confirmed"
    LIKELY = "Likely"
    POSSIBLE = "Possible"

    @classmethod
    def parse(cls, value, default: Confidence) -> Confidence:
        try:
            return cls(str(value).strip().capitalize())
        except ValueError:
            return default


class Finding(BaseModel):
    id: str
    severity: Severity
    confidence: Confidence
    title: str
    file: str
    line: int
    description: str
    attacker_scenario: str
    vuln_code: str
    fix_code: str
    vuln_type: str
    chain_components: list[str] = Field(default_factory=list)
    cwe: str | None = None       # e.g. "CWE-89"
    owasp: str | None = None     # e.g. "A03:2021"


class ScanStatus(str, Enum):
    QUEUED = "queued"
    FETCHING = "fetching"
    STATIC = "static"
    MAPPING = "mapping"
    TAINT = "taint"
    CHAINS = "chains"
    VERIFYING = "verifying"
    REPORTING = "reporting"
    DONE = "done"
    ERROR = "error"


# The steps a user sees, in order. The API serves these to the frontend.
SCAN_STEPS: dict[ScanStatus, str] = {
    ScanStatus.FETCHING: "Fetching your code",
    ScanStatus.STATIC: "Running static scanners",
    ScanStatus.MAPPING: "Mapping how your app works",
    ScanStatus.TAINT: "Following user input",
    ScanStatus.CHAINS: "Looking for combined weaknesses",
    ScanStatus.VERIFYING: "Removing false alarms",
    ScanStatus.REPORTING: "Writing your report",
}


class ScanProgress(BaseModel):
    scan_id: str
    status: ScanStatus
    repo_name: str = ""
    log_line: str = ""
    error: str | None = None


class ScanResult(BaseModel):
    scan_id: str
    repo_name: str
    findings: list[Finding]
    summary: dict[str, int]
    languages: list[str]
    files_scanned: int
    duration_seconds: float
    framework: str | None = None
    grade: str | None = None     # None: the scan was incomplete, so no grade is given
    risk_score: int = 0          # 0-100, higher is worse
    warnings: list[str] = Field(default_factory=list)
