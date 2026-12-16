"""Machine-readable JSON reporting."""

import json
from dataclasses import asdict

from cbput.models import ScanResult
from cbput.reporters.coverage import coverage_limitations


def render_json(result: ScanResult) -> str:
    report = asdict(result)
    report["rules_implemented"] = True
    report["active_rules"] = list(result.active_rules)
    report["coverage_limitations"] = coverage_limitations(result)
    return json.dumps(
        report,
        indent=2,
        ensure_ascii=False,
    )
