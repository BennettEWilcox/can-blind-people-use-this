"""Shared execution-derived reporting metadata."""

from cbput.models import ScanResult


def coverage_limitations(result: ScanResult) -> list[str]:
    limitations = list(result.analyzer_limitations)

    if not result.active_rules:
        limitations.append(
            "No analyzer rules completed successfully."
        )

    if result.observations:
        limitations.append(
            "Indeterminate observations require review. File coverage "
            "does not establish complete naming analysis."
        )

    limitations.extend([
        "Recognized source languages do not imply analyzer support.",
        "Coverage describes available checks only.",
        "Static analysis does not certify accessibility.",
    ])

    return list(dict.fromkeys(limitations))
