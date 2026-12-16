"""Export CBPUT source-analysis findings as SARIF 2.1.0."""

import json
from dataclasses import asdict
from pathlib import Path
from urllib.parse import quote

from cbput import __version__
from cbput.models import ScanResult
from cbput.reporters.coverage import coverage_limitations


def _artifact(path: str, root: Path) -> dict[str, str]:
    source = Path(path).resolve()
    try:
        relative = source.relative_to(root)
    except ValueError:
        return {"uri": source.as_uri()}
    return {"uri": quote(relative.as_posix(), safe="/"), "uriBaseId": "%SRCROOT%"}


def render_sarif(result: ScanResult, scan_root: Path) -> str:
    root = scan_root.expanduser().resolve()
    if root.is_file():
        root = root.parent
    rule_ids = sorted(
        set(result.active_rules)
        | {finding.rule_id for finding in result.findings}
        | {item.rule_id for item in result.observations}
    )
    indices = {rule_id: index for index, rule_id in enumerate(rule_ids)}
    records = []
    for finding in result.findings:
        level = finding.severity if finding.severity in {"error", "warning", "note"} else "warning"
        records.append({
            "ruleId": finding.rule_id,
            "ruleIndex": indices[finding.rule_id],
            "level": level,
            "message": {"text": finding.message},
            "locations": [{"physicalLocation": {
                "artifactLocation": _artifact(finding.file, root),
                # AST columns identify UTF-8 byte offsets. Let consumers use the
                # containing line rather than treating that offset as a SARIF column.
                "region": {"startLine": finding.line},
            }}],
            "properties": {
                "confidence": finding.confidence,
                "remediationStatus": finding.remediation_status,
                "standard": finding.standard,
                "sourceByteColumn": finding.column,
            },
        })

    run = {
        "tool": {"driver": {
            "name": "CBPUT",
            "semanticVersion": __version__,
            "rules": [{"id": rule_id} for rule_id in rule_ids],
        }},
        "originalUriBaseIds": {"%SRCROOT%": {"uri": root.as_uri().rstrip("/") + "/"}},
        "invocations": [{
            "executionSuccessful": not result.errors,
            "toolExecutionNotifications": [
                {"level": "error", "message": {"text": f"{error.file}: {error.message}"}}
                for error in result.errors
            ],
        }],
        "properties": {
            "coverage": asdict(result.coverage),
            "activeRules": list(result.active_rules),
            "observations": [
                asdict(item) for item in result.observations
            ],
            "coverageLimitations": coverage_limitations(result),
        },
        "results": records,
    }
    return json.dumps({
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [run],
    }, ensure_ascii=False, indent=2)
