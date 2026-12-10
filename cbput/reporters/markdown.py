"""Accessible Markdown reports for developer workflows."""

import html
import string

from cbput.models import ScanResult


def escape(value):
    """Treat source-derived content as literal report text."""
    value = html.escape(str(value), quote=False)
    value = value.replace("\r", " ").replace("\n", " ")

    return "".join(
        "\\" + char if char in string.punctuation
        and char not in "&;" else char
        for char in value
    )


def render_markdown(result: ScanResult) -> str:
    unresolved = sum(
        item.remediation_status == "unresolved"
        for item in result.findings
    )

    evidence = sum(
        item.remediation_status == "evidence_detected"
        for item in result.findings
    )

    lines = [
        "# Can Blind People Use This?",
        "",
        "## Accessibility analysis summary",
        "",
        f"- Files discovered: {result.files_discovered}",
        f"- Files analyzed: {result.files_analyzed}",
        f"- Reported findings: {len(result.findings)}",
        f"- Unresolved: {unresolved}",
        f"- Remediation evidence detected: {evidence}",
        f"- Scan errors: {len(result.errors)}",
        "",
        "## Findings",
        "",
    ]

    if not result.findings:
        lines.extend([
            "No findings matched the report criteria.",
            "",
        ])

    for index, finding in enumerate(result.findings, 1):
        lines.extend([
            f"### Finding {index}: {escape(finding.rule_id)}",
            "",
            escape(finding.message),
            "",
            f"- **Location:** {escape(finding.file)}:"
            f"{finding.line}:{finding.column}",
            f"- **Severity:** {escape(finding.severity)}",
            f"- **Confidence:** {escape(finding.confidence)}",
            f"- **Remediation status:** "
            f"{escape(finding.remediation_status)}",
            f"- **Element ID:** "
            f"{escape(finding.element_id or 'Not identified')}",
            f"- **Standard:** "
            f"{escape(finding.standard or 'Not specified')}",
            "",
            "**Screen reader impact:**",
            "",
            escape(finding.impact),
            "",
            "**Suggested remediation:**",
            "",
            escape(finding.remediation),
            "",
            "**Remediation evidence:**",
            "",
            escape(finding.evidence or "None identified"),
            "",
        ])

    if result.errors:
        lines.extend(["## Scan errors", ""])

        for error in result.errors:
            lines.append(
                f"- {escape(error.file)}: "
                f"{escape(error.message)}"
            )

        lines.append("")

    lines.extend([
        "## Analysis limitations",
        "",
        "Coverage: Gradio button labels and experimental "
        "contextual remediation evidence.",
        "",
        "Static analysis does not certify accessibility. "
        "Runtime verification and manual screen reader "
        "testing remain necessary.",
    ])

    return "\n".join(lines)
