"""Inspect inputs for a frozen runtime investigation without launching the app."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess

from benchmarks.ebook2audiobook import EXPECTED

AFTER_REVISION = "86fb20825155265411f8314bc85cdf2cf0ad9f10"


def _git(root, *args):
    return subprocess.check_output(
        ["git", "-c", "core.fsmonitor=false", "-C", str(root), *args],
        env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
        timeout=15,
    )


def _tool_version(toolchain, name):
    if toolchain is None:
        return None
    package = toolchain / "node_modules" / name / "package.json"
    if not package.is_file():
        return None
    metadata = json.loads(package.read_text(encoding="utf-8"))
    version = metadata.get("version")
    if metadata.get("name") != name or not isinstance(version, str) or not version:
        raise ValueError(f"Invalid package metadata for {name}.")
    return version


def inspect_runtime(root, *, toolchain=None):
    """Report revision and tools separately from isolation and runtime evidence."""
    root = Path(root).resolve(strict=True)
    actual_root = Path(os.fsdecode(_git(root, "rev-parse", "--show-toplevel").rstrip(b"\n"))).resolve()
    if root != actual_root:
        raise ValueError("Pass the root of the ebook2audiobook checkout.")
    revision = _git(root, "rev-parse", "HEAD").decode("ascii").strip()
    source = root / "lib" / "gradio.py"
    checksum = sha256(source.read_bytes()).hexdigest()
    expected_checksum = EXPECTED["after"]["sha256"]
    tracked = _git(root, "status", "--porcelain=v1", "-z", "--untracked-files=no")
    untracked = _git(root, "ls-files", "--others", "--exclude-standard", "-z")
    tools = {name: _tool_version(toolchain, name) for name in ("playwright", "axe-core")}
    blockers = []
    if revision != AFTER_REVISION:
        blockers.append("Checkout revision differs from the frozen after revision.")
    if checksum != expected_checksum:
        blockers.append("lib/gradio.py does not match the frozen after checksum.")
    if tracked:
        blockers.append("The checkout has tracked changes.")
    if untracked:
        blockers.append("The checkout contains untracked data or files.")
    blockers.extend(f"{name} package metadata is unavailable in the supplied toolchain."
                    for name, version in tools.items() if version is None)
    return {
        "revision": revision,
        "expected_revision": AFTER_REVISION,
        "source_sha256": checksum,
        "expected_source_sha256": expected_checksum,
        "source_matches": revision == AFTER_REVISION and checksum == expected_checksum,
        "tracked_changes": bool(tracked),
        "untracked_file_count": untracked.count(b"\0"),
        "optional_tools": tools,
        "blockers": blockers,
        "runtime_isolation": "unverified",
        "runtime_checks": "not run",
        "manual_screen_reader": "pending",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("--toolchain", type=Path, help="Root containing optional Node packages.")
    args = parser.parse_args()
    try:
        report = inspect_runtime(args.checkout, toolchain=args.toolchain)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(2, f"Runtime preflight could not inspect the checkout: {error}\n")
    print(json.dumps(report, indent=2))
    return int(bool(report["blockers"]))


if __name__ == "__main__":
    raise SystemExit(main())
