"""Run versioned functional naming fixtures and the frozen real-world case."""

import argparse
import ast
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import platform
from textwrap import dedent

from benchmarks.ebook2audiobook import EXPECTED
from benchmarks.functional_naming_cases import FROZEN_CONTROLS, PLAYBACK_ACTIONS, SOURCE_CASES, STATE_CASES
from cbput import __version__
from cbput.analyzers.callback_behavior import investigate_control
from cbput.analyzers.python import analyze_python, parse_source
from cbput.name_adequacy import assess_name
from cbput.name_recommendation import recommend_name


SUITE_VERSION = 1


def run_competitive_cases():
    report = {}
    for case in SOURCE_CASES:
        tree = ast.parse(dedent(case.source))
        findings = analyze_python(tree, Path(f"{case.name}.py"))
        if len(findings) != case.expected_findings:
            raise ValueError(f"{case.name}: expected {case.expected_findings} findings, got {len(findings)}")
        decisions = []
        for finding in findings:
            behavior = investigate_control(tree, finding)
            if behavior is None:
                raise ValueError(f"{case.name}: unable to investigate finding at line {finding.line}")
            result = recommend_name(behavior, existing_name=case.observed_name)
            actual = result.disposition, result.name
            expected = case.expected_disposition, case.expected_name
            if actual != expected:
                raise ValueError(f"{case.name}: expected {expected}, got {actual}")
            if case.expected_adequacy and (result.adequacy is None or result.adequacy.status != case.expected_adequacy):
                raise ValueError(f"{case.name}: expected {case.expected_adequacy} adequacy, got {result.adequacy}")
            decisions.append(asdict(result))
        report[case.name] = {"findings": len(findings), "decisions": decisions}

    for name, label, state, expected in STATE_CASES:
        result = assess_name(label, PLAYBACK_ACTIONS, state=state)
        if result.status != expected:
            raise ValueError(f"{name}: expected {expected}, got {result.status}")
        report[name] = {"state": state, "adequacy": asdict(result)}
    return report


def run_frozen(root):
    source = root / "after" / "gradio.py"
    if sha256(source.read_bytes()).hexdigest() != EXPECTED["after"]["sha256"]:
        raise ValueError("Frozen ebook2audiobook after snapshot checksum mismatch")
    tree = parse_source(source)
    report = {}
    for finding in analyze_python(tree, source):
        if finding.remediation_status != "unresolved":
            continue
        behavior = investigate_control(tree, finding)
        if behavior is None or len(behavior.callbacks) != 1:
            raise ValueError(f"Frozen finding at line {finding.line} lacks its expected callback context")
        variable = behavior.context.variable
        callback, = behavior.callbacks
        if variable in report or FROZEN_CONTROLS.get(variable) != (finding.line, callback.line):
            raise ValueError(f"Unexpected frozen control {variable} at line {finding.line}")
        result = recommend_name(behavior)
        if result.name is not None or result.disposition not in {"abstain", "review"}:
            raise ValueError(f"{variable}: automatic name emitted despite unresolved source or rendered evidence")
        report[variable] = {
            "finding_line": finding.line,
            "status_counts": dict(Counter(effect.status for effect in callback.body_effects)),
            "callback": asdict(callback),
            "control_uncertainties": behavior.context.uncertainties,
            "proxy_relationships": [asdict(link) for link in behavior.proxy_relationships],
            "proxy_indicators": behavior.proxy_indicators,
            "recommendation": asdict(result),
        }
    if report.keys() != FROZEN_CONTROLS.keys():
        raise ValueError(f"Missing frozen controls: {sorted(FROZEN_CONTROLS.keys() - report.keys())}")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path,
                        default=Path.home() / "cbput-benchmarks" / "ebook2audiobook")
    args = parser.parse_args()
    try:
        report = {
            "suite_version": SUITE_VERSION,
            "cbput_version": __version__,
            "environment": {"python": platform.python_version(), "os": platform.system(), "arch": platform.machine()},
            "scope": "Static source and supplied fixture evidence. No application or competitor execution.",
            "frozen_after_sha256": EXPECTED["after"]["sha256"],
            "competitive_cases": run_competitive_cases(),
            "frozen_controls": run_frozen(args.root.expanduser()),
        }
    except (OSError, ValueError) as error:
        parser.exit(1, f"Functional naming benchmark failed: {error}\n")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
