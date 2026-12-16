"""Accessible Markdown reports for developer workflows."""

import html
import string

from cbput.models import ScanResult
from cbput.reporters.coverage import coverage_limitations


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
        f"- Coverage status: {result.coverage.status}",
        f"- Candidate source files: {result.coverage.candidate_files}",
        f"- Analyzed source files: {result.coverage.analyzed_files}",
        f"- Active rules: {escape(', '.join(result.active_rules) or 'None')}",
        f"- Unsupported source files: {result.coverage.unsupported_files}",
        f"- Failed source files: {result.coverage.failed_files}",
        "- Coverage refers to available checks, not comprehensive accessibility.",
        f"- Reported findings: {len(result.findings)}",
        f"- Review observations: {len(result.observations)}",
        f"- Unresolved: {unresolved}",
        f"- Remediation evidence detected: {evidence}",
        f"- Scan errors: {len(result.errors)}",
        "",
    ]

    for language, counts in sorted(
        result.coverage.languages.items()
    ):
        lines.append(
            f"- Language {language}: "
            f"{counts['analyzed_files']} analyzed, "
            f"{counts['unsupported_files']} unsupported, "
            f"{counts['failed_files']} failed."
        )

    lines.extend(["", "## Findings", ""])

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

    if result.observations:
        lines.extend(["## Observations requiring review", ""])

        for observation in result.observations:
            lines.extend([
                f"### Review observation: {escape(observation.rule_id)}",
                "",
                f"- State: {escape(observation.state)}",
                f"- Location: {escape(observation.file)}:"
                f"{observation.line}:{observation.column}",
                f"- Reason: {escape(observation.reason)}",
                "",
                "Further review is required; this is not a confirmed finding.",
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

    lines.extend(["## Analysis limitations", ""])
    lines.extend(
        f"- {escape(item)}"
        for item in coverage_limitations(result)
    )
    lines.extend([
        "",
        "Runtime verification and manual screen reader "
        "testing remain necessary.",
    ])

    return "\n".join(lines)
