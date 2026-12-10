"""Accessible command-line interface."""

import argparse

from cbput import __version__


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

    args = parser.parse_args()

    if args.command == "scan":
        print("The scanner is not yet implemented.")
        return 2

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
