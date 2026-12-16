"""Execute the frozen, bounded CBPUT general web benchmark."""
import argparse
import base64
import hashlib
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent


def safe_path(root, name):
    rel = PurePosixPath(name)
    if rel.is_absolute() or ".." in rel.parts or "\\" in name:
        raise ValueError(f"Unsafe fixture path: {name}")
    return root.joinpath(*rel.parts)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=HERE.parents[1])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source = args.source.resolve()
    sys.path.insert(0, str(source))

    import cbput
    from cbput.scanner import scan_path
    from cbput.analyzers.html_source import parse_html_source
    from cbput.analyzers.html_naming import evaluate_document

    if not Path(cbput.__file__).resolve().is_relative_to(source):
        raise RuntimeError("Incorrect CBPUT source identity")

    spec = json.loads((HERE / "specification.json").read_text())
    bundle = json.loads((HERE / "fixtures.json").read_text())
    scenarios = spec["scenarios"]
    assert len(scenarios) == 80
    assert len({s["id"] for s in scenarios}) == 80
    assert len(bundle) == 40
    results = []

    with tempfile.TemporaryDirectory(prefix="cbput-web-") as tmp:
        for scenario in scenarios:
            sid = scenario["id"]
            result = {
                "id": sid,
                "category": scenario["category"],
                "description": scenario["description"],
                "checks": [],
            }
            results.append(result)

            if scenario["execution_status"] == "deferred":
                result["status"] = "deferred"
                continue

            root = safe_path(Path(tmp), sid)
            root.mkdir()
            expected = scenario["expected"]
            hashes = scenario["fixture_sha256"]
            assert set(bundle[sid]) == set(hashes)

            def check(label, actual, wanted):
                result["checks"].append({
                    "description": label,
                    "actual": actual,
                    "expected": wanted,
                    "passed": actual == wanted,
                })

            for name, checksum in hashes.items():
                path = safe_path(root, name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(base64.b64decode(
                    bundle[sid][name], validate=True
                ))
                check(f"Frozen fixture: {name}", digest(path), checksum)

            target = safe_path(root, scenario["scan_path"])

            if scenario["category"] == "native_html_naming":
                assessments = list(evaluate_document(parse_html_source(target)))
                rule = scenario.get("expected_rule")
                if scenario["expected_state"] != "excluded":
                    assert rule
                    check("Native naming assessment count", len(assessments), 1)
                    if len(assessments) == 1:
                        item = assessments[0]
                        check("Source naming classification",
                              item.evidence.state, scenario["expected_state"])
                        check("Native naming rule", item.rule_id, rule)
                else:
                    check("Excluded element assessment count", len(assessments), 0)

            if "api_max_source_bytes" in scenario:
                report = scan_path(
                    target,
                    max_source_bytes=scenario["api_max_source_bytes"],
                )
                check("Resource-limit API: coverage",
                      report.coverage.status, expected["coverage"])
                check("Resource-limit API: errors",
                      len(report.errors), expected["errors"])
                check("Resource-limit API: failed_files",
                      report.coverage.failed_files, expected["failed_files"])
                check("Failed analysis cannot claim active rules",
                      sorted(report.active_rules), [])
            else:
                reports = {}
                for mode in ("default", "strict"):
                    command = [
                        sys.executable, "-E", "-B", "-W", "error",
                        "-m", "cbput", "scan", str(target),
                        "--format", "json",
                    ]
                    command += scenario.get("cli_options", [])
                    if mode == "strict":
                        command.append("--strict-coverage")
                    run = subprocess.run(
                        command, cwd=source, capture_output=True,
                        text=True, timeout=60,
                    )
                    report = json.loads(run.stdout)
                    reports[mode] = report
                    check(f"{mode}: exit code",
                          run.returncode, expected[f"{mode}_exit"])
                    for key, wanted in expected.items():
                        if key.endswith("_exit"):
                            continue
                        if key == "coverage":
                            actual = report["coverage"]["status"]
                        elif key in ("findings", "errors", "observations"):
                            actual = len(report[key])
                        else:
                            actual = report["coverage"][key]
                        check(f"{mode}: {key}", actual, wanted)

                    if scenario.get("expected_rule"):
                        if expected.get("findings"):
                            check(f"{mode}: finding rule",
                                  [f["rule_id"] for f in report["findings"]],
                                  [scenario["expected_rule"]])
                        if expected.get("observations"):
                            check(f"{mode}: observation rule",
                                  [o["rule_id"] for o in report["observations"]],
                                  [scenario["expected_rule"]])
                            check(f"{mode}: observation state",
                                  [o["state"] for o in report["observations"]],
                                  [scenario["expected_state"]])

                check("Strict mode preserves report evidence",
                      reports["strict"], reports["default"])
                if expected["coverage"] == "error":
                    check("Failed analysis cannot claim active rules",
                          reports["default"]["active_rules"], [])

            for name, checksum in hashes.items():
                check(f"Fixture preserved: {name}",
                      digest(safe_path(root, name)), checksum)

            result["status"] = (
                "passed" if all(c["passed"] for c in result["checks"])
                else "failed"
            )
            print(sid, result["status"], scenario["description"], flush=True)

    counts = Counter(r["status"] for r in results)
    summary = {
        "specified_scenarios": len(results),
        "executed_scenarios": counts["passed"] + counts["failed"],
        "passed": counts["passed"],
        "failed": counts["failed"],
        "deferred": counts["deferred"],
        "category_results": {
            category: dict(Counter(
                r["status"] for r in results if r["category"] == category
            ))
            for category in spec["categories"]
        },
        "accessibility_compliance_established": False,
        "browser_computed_names_validated": False,
    }
    with args.output.open("x") as out:
        json.dump({"summary": summary, "results": results}, out, indent=2)
        out.write("\n")

    print(json.dumps(summary, indent=2))
    return int(not (
        counts["passed"] == 40 and counts["deferred"] == 40
        and counts["failed"] == 0
    ))


if __name__ == "__main__":
    sys.exit(main())
