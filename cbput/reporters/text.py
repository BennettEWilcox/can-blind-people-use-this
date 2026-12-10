"""Screen-reader-friendly plain-text reporting."""

from cbput.models import ScanResult


def render_text(result: ScanResult) -> str:
    lines = [
        "Can Blind People Use This?",
        "Accessibility source analysis",
        "",
        f"Files discovered: {result.files_discovered}",
        f"Files analyzed: {result.files_analyzed}",
        f"Findings: {len(result.findings)}",
        f"Unresolved: {sum(f.remediation_status == 'unresolved' for f in result.findings)}",
        f"Remediation evidence: {sum(f.remediation_status == 'evidence_detected' for f in result.findings)}",
        f"Scan errors: {len(result.errors)}",
        "",
    ]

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

    for error in result.errors:
        lines.append(
            f"Scan error: {error.file}: {error.message}"
        )

    lines.extend([
        "",
        "Analysis coverage: Gradio button labels and experimental contextual remediation evidence.",
        "Static analysis does not certify accessibility.",
    ])

    return "\n".join(lines)
