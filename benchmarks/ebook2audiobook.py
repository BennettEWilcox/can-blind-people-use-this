"""Reproduce the initial real-world CBPUT benchmark."""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from cbput.scanner import scan_path


EXPECTED = {
    "before": {
        "sha256": (
            "894c609bacaf832c7de34b7154ccc548d"
            "7fe7dfc6f2d0f449ec5f4614039ea1e"
        ),
        "unresolved": 23,
        "evidence_detected": 0,
    },
    "after": {
        "sha256": (
            "e56049273cbb9c8364375528e1c771f57"
            "cda928d45bd667f546008ce5db5a3b8"
        ),
        "unresolved": 5,
        "evidence_detected": 18,
    },
}


def main():
    root = (
        Path(sys.argv[1]).expanduser()
        if len(sys.argv) > 1
        else Path.home()
        / "cbput-benchmarks"
        / "ebook2audiobook"
    )

    report = {}

    for revision, expected in EXPECTED.items():
        path = root / revision / "gradio.py"

        if not path.is_file():
            raise SystemExit(
                f"Missing benchmark file: {path}"
            )

        checksum = hashlib.sha256(
            path.read_bytes()
        ).hexdigest()

        if checksum != expected["sha256"]:
            raise SystemExit(
                f"Checksum mismatch: {revision}"
            )

        result = scan_path(path)

        counts = Counter(
            item.remediation_status
            for item in result.findings
        )

        actual = {
            "sha256": checksum,
            "unresolved": counts["unresolved"],
            "evidence_detected": counts["evidence_detected"],
        }

        if result.errors:
            raise SystemExit(
                f"Scan errors in {revision}: "
                f"{result.errors}"
            )

        if len(result.findings) != 23:
            raise SystemExit(
                f"Unexpected finding count: {revision}"
            )

        if actual != expected:
            raise SystemExit(
                f"Regression detected: {revision}\n"
                f"Expected: {expected}\n"
                f"Actual: {actual}"
            )

        report[revision] = {
            **actual,
            "findings": len(result.findings),
            "errors": len(result.errors),
            "unresolved_elements": [
                {
                    "line": item.line,
                    "element_id": item.element_id,
                }
                for item in result.findings
                if item.remediation_status == "unresolved"
            ],
        }

    print(json.dumps(report, indent=2))
    print("\nBenchmark passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
