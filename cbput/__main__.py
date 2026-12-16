"""Accessible command-line interface."""

import argparse
import sys
from pathlib import Path

from cbput import __version__
from cbput.scanner import scan_path, DEFAULT_MAX_SOURCE_BYTES
from cbput.reporters.text import render_text
from cbput.reporters.json import render_json
from cbput.reporters.markdown import render_markdown
from cbput.reporters.sarif import render_sarif
from cbput.reporters.filters import filter_result
from cbput.review_command import review_correction
from cbput.source_edits import SourceEditError


def positive_integer(value):
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(
            "A positive integer is required."
        )

    if number <= 0:
        raise argparse.ArgumentTypeError(
            "A positive integer is required."
        )

    return number


def main():
    parser = argparse.ArgumentParser(
        prog="cbput",
        description=(
            "Can Blind People Use This? "
            "Screen reader accessibility source-code analysis."
        ),
        epilog=(
            "Exit codes: 0 = no reported findings; "
            "1 = reported findings; "
            "2 = scan, output or usage error; "
            "3 = unsupported or incomplete analysis."
        ),
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"CBPUT {__version__}",
    )

    commands = parser.add_subparsers(dest="command")

    scan = commands.add_parser(
        "scan",
        help="Analyze source code for accessibility barriers.",
    )

    scan.add_argument(
        "path",
        help="Source file or project directory.",
    )

    scan.add_argument(
        "--format",
        choices=["text", "json", "markdown", "sarif"],
        default="text",
        help="Report format. Default: text.",
    )

    scan.add_argument(
        "--strict-coverage",
        action="store_true",
        help="Reject incomplete coverage or indeterminate evidence with exit code 3.",
    )

    scan.add_argument(
        "--confidence",
        choices=["all", "high", "low"],
        default="all",
        help="Filter findings by confidence.",
    )

    scan.add_argument(
        "--status",
        choices=[
            "all", "unresolved", "evidence_detected"
        ],
        default="all",
        help="Filter findings by remediation status.",
    )

    scan.add_argument(
        "--output",
        type=Path,
        help=(
            "Save report to a new file. "
            "Existing files are not overwritten."
        ),
    )

    scan.add_argument(
        "--max-source-mib",
        type=positive_integer,
        default=DEFAULT_MAX_SOURCE_BYTES // 1048576,
        help="Maximum source-file size in MiB. Default: 10.",
    )

    review = commands.add_parser(
        "review-correction", help="Review one source-backed correction and optionally verify an approved patch in a new copy."
    )
    review.add_argument("path", help="Root of the source project.")
    review.add_argument("--file", required=True, help="Project-relative Python file, using forward slashes.")
    review.add_argument("--line", required=True, type=positive_integer)
    review.add_argument("--column", type=positive_integer, help="Optional one-based UTF-8 byte column.")
    review.add_argument("--approve-name", help="Explicitly approve the exact recommendation for source review.")
    output = review.add_mutually_exclusive_group()
    output.add_argument("--patch-output", type=Path, help="Write the patch to a new file for review.")
    output.add_argument("--apply-to-copy", type=Path, help="Export a new verified, disposable Python source copy.")
    review.add_argument("--approve-patch-sha256", help="Approve the exact patch hash before applying in a copy.")

    args = parser.parse_args()

    if args.command == "review-correction":
        try:
            return review_correction(args)
        except (OSError, SyntaxError, UnicodeError, LookupError, SourceEditError) as error:
            print(f"Correction review error: {error}", file=sys.stderr)
            return 2

    if args.command != "scan":
        parser.print_help()
        return 0

    result = scan_path(
        Path(args.path),
        max_source_bytes=args.max_source_mib * 1048576,
    )

    total_findings = len(result.findings)

    result = filter_result(
        result,
        confidence=args.confidence,
        status=args.status,
    )

    renderers = {
        "text": render_text,
        "json": render_json,
        "markdown": render_markdown,
    }

    if args.format == "sarif":
        report = render_sarif(result, Path(args.path))
    else:
        report = renderers[args.format](result)

    if (
        args.confidence != "all"
        or args.status != "all"
    ):
        print(
            f"Reporting {len(result.findings)} of "
            f"{total_findings} findings. "
            f"Confidence: {args.confidence}. "
            f"Status: {args.status}.",
            file=sys.stderr,
        )

    if args.output is not None:
        destination = args.output.expanduser()

        try:
            with destination.open(
                "x", encoding="utf-8"
            ) as stream:
                stream.write(report + "\n")

        except (OSError, UnicodeError) as error:
            print(
                f"Report output error: {error}",
                file=sys.stderr,
            )
            return 2

        print(
            f"Report saved to: {destination}",
            file=sys.stderr,
        )

    else:
        print(report)

    if result.errors:
        return 2

    if result.coverage.status in {
        "unsupported", "no_applicable_sources"
    }:
        return 3

    if (
        args.strict_coverage
        and (
            result.coverage.status == "partial"
            or any(
                item.state == "indeterminate"
                for item in result.observations
            )
        )
    ):
        return 3

    if result.findings:
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
