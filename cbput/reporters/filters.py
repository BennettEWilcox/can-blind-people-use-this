"""Filter findings without hiding scan errors."""

from dataclasses import replace

from cbput.models import ScanResult


def filter_result(
    result: ScanResult,
    *,
    confidence="all",
    status="all",
) -> ScanResult:
    return replace(
        result,
        findings=[
            finding for finding in result.findings
            if (
                confidence == "all"
                or finding.confidence == confidence
            )
            and (
                status == "all"
                or finding.remediation_status == status
            )
        ],
    )
