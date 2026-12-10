"""Measure full-project scan performance and consistency."""

import argparse
import json
import platform
import statistics
import subprocess
import time
import tracemalloc

from collections import Counter
from pathlib import Path

from cbput.scanner import discover_sources, scan_path


def git_revision(root):
    try:
        return subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=10,
        ).strip()
    except (
        OSError,
        subprocess.CalledProcessError,
        subprocess.TimeoutExpired,
    ):
        return None


def main():
    parser = argparse.ArgumentParser(
        description="Benchmark a CBPUT application scan."
    )

    parser.add_argument("path", type=Path)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument(
        "--max-files", type=int, default=1000
    )
    parser.add_argument(
        "--memory", action="store_true"
    )

    args = parser.parse_args()

    if args.runs < 1 or args.max_files < 1:
        parser.error(
            "Runs and maximum files must be positive."
        )

    root = args.path.expanduser().resolve()

    if not root.is_dir():
        parser.error("A project directory is required.")

    sources = list(discover_sources(root))

    if not 0 < len(sources) <= args.max_files:
        parser.error(
            f"Discovered {len(sources)} files; "
            f"allowed range is 1 to {args.max_files}."
        )

    timings = []
    baseline = None
    consistent = True

    for _ in range(args.runs):
        started = time.perf_counter()
        result = scan_path(root)
        timings.append(time.perf_counter() - started)

        if baseline is None:
            baseline = result
        else:
            consistent = consistent and result == baseline

    report = {
        "repository": str(root),
        "revision": git_revision(root),
        "environment": {
            "system": platform.system(),
            "architecture": platform.machine(),
            "python": platform.python_version(),
        },
        "runs": args.runs,
        "files_discovered": baseline.files_discovered,
        "files_analyzed": baseline.files_analyzed,
        "findings": len(baseline.findings),
        "errors": len(baseline.errors),
        "confidence": dict(sorted(Counter(
            item.confidence
            for item in baseline.findings
        ).items())),
        "remediation_status": dict(sorted(Counter(
            item.remediation_status
            for item in baseline.findings
        ).items())),
        "elapsed_seconds": [
            round(value, 4) for value in timings
        ],
        "median_seconds": round(
            statistics.median(timings), 4
        ),
        "consistent_results": consistent,
    }

    if args.memory:
        tracemalloc.start()

        try:
            measured = scan_path(root)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()

        report["peak_traced_python_memory_mib"] = round(
            peak / 1048576, 2
        )

        consistent = consistent and measured == baseline
        report["consistent_results"] = consistent

    report["scan_errors"] = [
        {"file": item.file, "message": item.message}
        for item in baseline.errors
    ]

    print(json.dumps(report, indent=2))

    return 0 if consistent and not baseline.errors else 2


if __name__ == "__main__":
    raise SystemExit(main())
