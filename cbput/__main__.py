"""Accessible command-line interface."""

import argparse
from pathlib import Path

from cbput import __version__
from cbput.scanner import scan_path
from cbput.reporters.text import render_text
from cbput.reporters.json import render_json


def main():
    parser = argparse.ArgumentParser(
        prog="cbput",
        description=(
            "Can Blind People Use This? "
            "Screen reader accessibility source-code analysis."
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
        choices=["text", "json"],
        default="text",
        help="Report format. Default: text.",
    )

    args = parser.parse_args()

    if args.command != "scan":
        parser.print_help()
        return 0

    result = scan_path(Path(args.path))

    if args.format == "json":
        print(render_json(result))
    else:
        print(render_text(result))

    if result.errors:
        return 2

    if result.findings:
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
