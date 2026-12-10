"""Discover and analyze supported source files."""

import os
import subprocess
from pathlib import Path

from cbput.analyzers.python import (
    analyze_python,
    parse_source,
)
from cbput.models import ScanError, ScanResult
from cbput.analyzers.imports import ProjectImports


DEFAULT_MAX_SOURCE_BYTES = 10 * 1024 * 1024


EXCLUDED_DIRECTORIES = frozenset({
    ".git",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    "node_modules",
    "python_env",
    "e2a_pip_cache",
    "pip_cache",
    "uv_cache",
    ".cache",
    "site-packages",
    "build",
    "dist",
    ".pytest_cache",
    ".ruff_cache",
    ".mypy_cache",
})


def git_sources(root: Path):
    """Return Git-visible source files, or None outside Git."""
    try:
        probe = subprocess.run(
            [
                "git", "-C", str(root),
                "rev-parse", "--is-inside-work-tree",
            ],
            capture_output=True,
            check=False,
            timeout=10,
        )

        if (
            probe.returncode != 0
            or probe.stdout.strip() != b"true"
        ):
            return None

        listing = subprocess.run(
            [
                "git", "-C", str(root),
                "ls-files", "-z",
                "--cached", "--others",
                "--exclude-standard", "--", ".",
            ],
            capture_output=True,
            check=True,
            timeout=30,
        )

    except FileNotFoundError:
        return None

    except (
        subprocess.CalledProcessError,
        subprocess.TimeoutExpired,
    ) as error:
        raise OSError(
            f"Git source discovery failed: {error}"
        ) from error

    paths = set()

    for raw in listing.stdout.split(b"\0"):
        if not raw:
            continue

        relative = Path(os.fsdecode(raw))

        if (
            relative.is_absolute()
            or ".." in relative.parts
            or relative.suffix != ".py"
        ):
            continue

        if any(
            part in EXCLUDED_DIRECTORIES
            or part.startswith(".")
            for part in relative.parts[:-1]
        ):
            continue

        path = root / relative

        if any(
            (root.joinpath(*relative.parts[:index])).is_symlink()
            for index in range(1, len(relative.parts) + 1)
        ):
            continue

        if path.is_file():
            paths.add(path)

    return sorted(paths)


def discover_sources(root: Path):
    """Yield Python files without following symlinks."""
    if root.is_symlink():
        return

    if root.is_file():
        if root.suffix == ".py":
            yield root
        return

    tracked = git_sources(root)

    if tracked is not None:
        yield from tracked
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


def scan_path(
    root: Path,
    *,
    max_source_bytes: int = DEFAULT_MAX_SOURCE_BYTES,
) -> ScanResult:
    result = ScanResult()
    root = root.expanduser()

    if max_source_bytes <= 0:
        raise ValueError(
            "max_source_bytes must be positive"
        )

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

    try:
        sources = list(discover_sources(root))
    except OSError as error:
        result.errors.append(
            ScanError(str(root), str(error))
        )
        return result

    for path in sources:
        result.files_discovered += 1

        try:
            size = path.stat().st_size

            if size > max_source_bytes:
                result.errors.append(
                    ScanError(
                        str(path),
                        f"Source file exceeds size limit: "
                        f"{size} bytes; limit "
                        f"{max_source_bytes} bytes.",
                    )
                )
                continue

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
