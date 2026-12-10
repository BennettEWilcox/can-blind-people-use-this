"""Discover and analyze supported source files."""

import os
from pathlib import Path

from cbput.analyzers.python import (
    analyze_python,
    parse_source,
)
from cbput.models import ScanError, ScanResult
from cbput.analyzers.imports import ProjectImports


EXCLUDED_DIRECTORIES = frozenset({
    ".git",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    "node_modules",
    "site-packages",
    "build",
    "dist",
    ".pytest_cache",
    ".ruff_cache",
    ".mypy_cache",
})


def discover_sources(root: Path):
    """Yield Python files without following symlinks."""
    if root.is_symlink():
        return

    if root.is_file():
        if root.suffix == ".py":
            yield root
        return

    for directory, subdirs, files in os.walk(
        root,
        followlinks=False,
    ):
        subdirs[:] = sorted(
            name for name in subdirs
            if name not in EXCLUDED_DIRECTORIES
            and not name.startswith(".")
            and not (Path(directory) / name).is_symlink()
        )

        for name in sorted(files):
            path = Path(directory) / name
            if path.suffix == ".py" and not path.is_symlink():
                yield path


def scan_path(root: Path) -> ScanResult:
    result = ScanResult()
    root = root.expanduser()

    if not root.exists():
        result.errors.append(
            ScanError(str(root), "Path does not exist.")
        )
        return result

    if root.is_symlink():
        result.errors.append(
            ScanError(str(root), "Symbolic links are not scanned.")
        )
        return result

    trees = {}

    for path in discover_sources(root):
        result.files_discovered += 1

        try:
            trees[path] = parse_source(path)
        except (OSError, SyntaxError, UnicodeError, LookupError) as error:
            result.errors.append(
                ScanError(str(path), str(error))
            )

    imports = (
        ProjectImports(root, trees)
        if root.is_dir()
        else None
    )

    for path, tree in trees.items():
        try:
            imported_bindings = (
                imports.framework_bindings(path, tree)
                if imports is not None
                else None
            )

            findings = analyze_python(
                tree, path, imported_bindings
            )

            result.findings.extend(findings)
            result.files_analyzed += 1

        except (OSError, SyntaxError, UnicodeError, LookupError) as error:
            result.errors.append(
                ScanError(str(path), str(error))
            )

    result.findings.sort(
        key=lambda item: (
            item.file,
            item.line,
            item.column,
            item.rule_id,
        )
    )

    return result
