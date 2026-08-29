from __future__ import annotations

from enum import Enum
from typing import Optional
from pydantic import BaseModel


class Severity(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class Confidence(str, Enum):
    CONFIRMED = "Confirmed"
    LIKELY = "Likely"
    POSSIBLE = "Possible"


class CodeSnippet(BaseModel):
    file: str
    line: int
    code: str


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
    vuln_type: str  # e.g. "SQL Injection", "Hardcoded Secret"
    chain_components: list[str] = []  # filled by ChainAgent for chained vulns


class ScanStatus(str, Enum):
    QUEUED = "queued"
    MAPPING = "mapping"
    STATIC = "static"
    TAINT = "taint"
    CHAINS = "chains"
    VERIFYING = "verifying"
    REPORTING = "reporting"
    DONE = "done"
    ERROR = "error"


class ScanProgress(BaseModel):
    scan_id: str
    status: ScanStatus
    step: int          # 0-4 matching frontend steps
    total_steps: int = 5
    log_line: str = ""
    error: Optional[str] = None


class ScanResult(BaseModel):
    scan_id: str
    repo_name: str
    findings: list[Finding]
    summary: dict[str, int]   # {"CRITICAL": 3, "HIGH": 4, ...}
    languages: list[str]
    files_scanned: int
    duration_seconds: float
