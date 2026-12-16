"""Adapt native HTML naming evidence to the scanner contract."""

from cbput.analyzers.html_naming import (
    BUTTON_RULE,
    LINK_RULE,
    FORM_RULE,
    evaluate_document,
)
from cbput.models import AnalyzerResult, Finding, Observation


RULE_DETAILS = {
    BUTTON_RULE: (
        "native HTML button",
        "Provide a descriptive button name using supported text or naming attributes.",
    ),
    LINK_RULE: (
        "native HTML hyperlink",
        "Provide descriptive link text or an appropriate accessible naming attribute.",
    ),
    FORM_RULE: (
        "supported native HTML form control",
        "Provide an appropriate native label association or supported naming mechanism.",
    ),
}


def analyze_html(document, path, context):
    findings = []
    observations = []

    for assessment in evaluate_document(document):
        element = assessment.element
        evidence = assessment.evidence
        rule = assessment.rule_id

        ids = element.values("id")
        element_id = ids[0] if len(ids) == 1 else ""

        if evidence.state == "present":
            continue

        if evidence.state == "indeterminate":
            observations.append(Observation(
                rule_id=rule,
                file=str(path),
                line=element.line,
                column=element.column,
                state="indeterminate",
                reason=evidence.reason,
                element_id=element_id,
            ))
            continue

        if evidence.state != "absent":
            raise ValueError("Unexpected HTML naming evidence state.")

        control, remediation = RULE_DETAILS[rule]

        findings.append(Finding(
            rule_id=rule,
            file=str(path),
            line=element.line,
            column=element.column,
            severity="warning",
            confidence="high",
            message=(
                f"No supported naming evidence detected for {control} "
                "in the static source."
            ),
            impact=(
                "A screen reader user may be unable to identify the "
                "control or its intended purpose."
            ),
            remediation=remediation + " Verify the rendered accessible name.",
            standard="WCAG 2.2 SC 4.1.2",
            element_id=element_id,
            remediation_status="unresolved",
        ))

    return AnalyzerResult(tuple(findings), tuple(observations))
