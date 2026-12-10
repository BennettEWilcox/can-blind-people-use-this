"""Machine-readable JSON reporting."""

import json
from dataclasses import asdict

from cbput.models import ScanResult


def render_json(result: ScanResult) -> str:
    report = asdict(result)
    report["rules_implemented"] = True
    report["active_rules"] = ["CBPUT-GR001"]
    return json.dumps(
        report,
        indent=2,
        ensure_ascii=False,
    )
