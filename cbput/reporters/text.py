"""Screen-reader-friendly plain-text reporting."""

from cbput.models import ScanResult
from cbput.reporters.coverage import coverage_limitations


def render_text(result: ScanResult) -> str:
    lines = [
        "Can Blind People Use This?",
        "Accessibility source analysis",
        "",
        f"Files discovered: {result.files_discovered}",
        f"Files analyzed: {result.files_analyzed}",
        f"Coverage status: {result.coverage.status}",
        f"Candidate source files: {result.coverage.candidate_files}",
        f"Analyzed source files: {result.coverage.analyzed_files}",
        f"Active rules: {', '.join(result.active_rules) or 'None'}",
        f"Unsupported source files: {result.coverage.unsupported_files}",
        f"Failed source files: {result.coverage.failed_files}",
        "Coverage refers to available checks, not comprehensive accessibility.",
        f"Findings: {len(result.findings)}",
        f"Review observations: {len(result.observations)}",
        f"Unresolved: {sum(f.remediation_status == 'unresolved' for f in result.findings)}",
        f"Remediation evidence: {sum(f.remediation_status == 'evidence_detected' for f in result.findings)}",
        f"Scan errors: {len(result.errors)}",
        "",
    ]

    for language, counts in sorted(
        result.coverage.languages.items()
    ):
        lines.append(
            f"Language {language}: "
            f"{counts['analyzed_files']} analyzed, "
            f"{counts['unsupported_files']} unsupported, "
            f"{counts['failed_files']} failed."
        )

    for finding in result.findings:
        lines.extend([
            f"{finding.rule_id}: {finding.message}",
            f"Location: {finding.file}:{finding.line}:{finding.column}",
            f"Severity: {finding.severity}",
            f"Confidence: {finding.confidence}",
            f"Remediation status: {finding.remediation_status}",
            f"Evidence: {finding.evidence or 'None identified'}",
            f"Screen reader impact: {finding.impact}",
            f"Suggested remediation: {finding.remediation}",
            f"Standard: {finding.standard or 'Not specified'}",
            "",
        ])

    for observation in result.observations:
        lines.extend([
            f"Review observation: {observation.rule_id}",
            f"State: {observation.state}",
            f"Location: {observation.file}:{observation.line}:{observation.column}",
            f"Reason: {observation.reason}",
            "Further review is required; this is not a confirmed finding.",
            "",
        ])

    for error in result.errors:
        lines.append(
            f"Scan error: {error.file}: {error.message}"
        )

    lines.extend(["", "Analysis limitations:"])
    lines.extend(coverage_limitations(result))

    return "\n".join(lines)
