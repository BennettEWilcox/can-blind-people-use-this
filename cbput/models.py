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


@dataclass(frozen=True)
class Observation:
    """Source evidence requiring review, not a finding."""

    rule_id: str
    file: str
    line: int
    column: int
    state: str
    reason: str
    element_id: str = ""


@dataclass(frozen=True)
class AnalyzerResult:
    """Extended result contract alongside legacy finding lists."""

    findings: tuple[Finding, ...] = ()
    observations: tuple[Observation, ...] = ()


@dataclass
class ScanCoverage:
    """Coverage of available checks, not accessibility compliance."""

    status: str = "no_applicable_sources"
    candidate_files: int = 0
    analyzed_files: int = 0
    unsupported_files: int = 0
    failed_files: int = 0
    languages: dict[str, dict[str, int]] = field(
        default_factory=dict
    )


@dataclass
class ScanResult:
    files_discovered: int = 0
    files_analyzed: int = 0
    findings: list[Finding] = field(default_factory=list)
    errors: list[ScanError] = field(default_factory=list)
    coverage: ScanCoverage = field(default_factory=ScanCoverage)
    active_rules: list[str] = field(default_factory=list)
    analyzer_limitations: list[str] = field(default_factory=list)
    observations: list[Observation] = field(default_factory=list)
