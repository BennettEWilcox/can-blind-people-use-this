"""Structured accessibility analysis results."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Finding:
    rule_id: str
    file: str
    line: int
    column: int
    severity: str
    confidence: str
    message: str
    impact: str
    remediation: str
    standard: str = ""
    element_id: str = ""
    remediation_status: str = "unresolved"
    evidence: str = ""


@dataclass(frozen=True)
class ScanError:
    file: str
    message: str


@dataclass
class ScanResult:
    files_discovered: int = 0
    files_analyzed: int = 0
    findings: list[Finding] = field(default_factory=list)
    errors: list[ScanError] = field(default_factory=list)
