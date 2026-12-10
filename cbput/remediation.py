"""Structured, reviewable accessibility remediation proposals."""

from dataclasses import dataclass
from typing import Literal

from cbput.models import Finding


@dataclass(frozen=True)
class SourceEdit:
    file: str
    start: int
    end: int
    original: bytes
    replacement: bytes
    source_sha256: str

    def __post_init__(self):
        if not self.file.strip():
            raise ValueError("Source file is required.")
        if self.start < 0 or self.end < self.start:
            raise ValueError("Invalid byte range.")
        if self.end - self.start != len(self.original):
            raise ValueError("Original content does not match byte range.")
        if self.original == self.replacement:
            raise ValueError("Source edit must change content.")
        if len(self.source_sha256) != 64 or any(c not in "0123456789abcdef" for c in self.source_sha256):
            raise ValueError("Invalid SHA-256 fingerprint.")


@dataclass(frozen=True)
class RemediationProposal:
    finding: Finding
    strategy: str
    confidence: Literal["high", "medium", "low"]
    disposition: Literal["patch_candidate", "manual_review"]
    rationale: str
    proposed_name: str = ""
    risks: tuple[str, ...] = ()
    edits: tuple[SourceEdit, ...] = ()
    verification: tuple[str, ...] = ()

    def __post_init__(self):
        if self.confidence not in {"high", "medium", "low"}:
            raise ValueError("Invalid correction confidence.")
        if self.disposition not in {"patch_candidate", "manual_review"}:
            raise ValueError("Invalid correction disposition.")
        if not self.strategy.strip() or not self.rationale.strip():
            raise ValueError("Strategy and rationale are required.")
        if self.disposition == "patch_candidate":
            if not self.edits or not self.verification:
                raise ValueError("Patch candidates require edits and verification.")
            if self.confidence != "high":
                raise ValueError("Patch candidates require high correction confidence.")
            if self.finding.remediation_status != "unresolved":
                raise ValueError("Finding must be unresolved.")
        elif self.edits:
            raise ValueError("Manual review proposals cannot contain executable edits.")
