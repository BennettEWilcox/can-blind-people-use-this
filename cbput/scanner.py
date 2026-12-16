"""Discover and analyze supported source files."""

import os
import subprocess
from pathlib import Path

from cbput.analyzers.registry import (
    DEFAULT_REGISTRY,
    recognize_language,
)
from cbput.models import AnalyzerResult, ScanError, ScanResult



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


SOURCE_LANGUAGES = {
    extension: language
    for language, capability in DEFAULT_REGISTRY.items()
    for extension in capability.extensions
}


def source_language(path: Path) -> str:
    return recognize_language(path)


def is_candidate_source(path: Path) -> bool:
    return source_language(path) != "unknown"


def is_supported_source(path: Path) -> bool:
    # Preserve the established Python discovery contract.
    return path.suffix == ".py"


def git_sources(root: Path, *, candidate=False):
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
            or not (
                is_candidate_source(relative)
                if candidate
                else is_supported_source(relative)
            )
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
    yield from _discover_sources(root, candidate=False)


def discover_candidate_sources(root: Path):
    yield from _discover_sources(root, candidate=True)


def _discover_sources(root: Path, *, candidate):
    """Yield Python files without following symlinks."""
    if root.is_symlink():
        return

    if root.is_file():
        if candidate or is_supported_source(root):
            yield root
        return

    tracked = (
        git_sources(root, candidate=True)
        if candidate
        else git_sources(root)
    )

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
            eligible = (
                is_candidate_source(path)
                if candidate
                else is_supported_source(path)
            )
            if eligible and not path.is_symlink():
                if candidate and not path.is_file():
                    continue
                yield path


def _coverage_counts(result, path):
    language = source_language(path)
    return result.coverage.languages.setdefault(
        language,
        {
            "candidate_files": 0,
            "analyzed_files": 0,
            "unsupported_files": 0,
            "failed_files": 0,
        },
    )


def _finalize_coverage(result):
    coverage = result.coverage

    coverage.analyzed_files = sum(
        counts["analyzed_files"]
        for counts in coverage.languages.values()
    )

    coverage.failed_files = (
        coverage.candidate_files
        - coverage.analyzed_files
        - coverage.unsupported_files
    )

    result.active_rules = sorted(set(result.active_rules))
    result.analyzer_limitations = sorted(
        set(result.analyzer_limitations)
    )

    if result.errors:
        coverage.status = "error"
    elif not coverage.candidate_files:
        coverage.status = "no_applicable_sources"
    elif not coverage.analyzed_files:
        coverage.status = "unsupported"
    elif coverage.unsupported_files:
        coverage.status = "partial"
    else:
        coverage.status = "complete"

    for counts in coverage.languages.values():
        counts["failed_files"] = (
            counts["candidate_files"]
            - counts["analyzed_files"]
            - counts["unsupported_files"]
        )

    return result


def scan_path(
    root: Path,
    *,
    max_source_bytes: int = DEFAULT_MAX_SOURCE_BYTES,
    registry=DEFAULT_REGISTRY,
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
        return _finalize_coverage(result)

    if root.is_symlink():
        result.errors.append(
            ScanError(str(root), "Symbolic links are not scanned.")
        )
        return _finalize_coverage(result)

    registry = dict(registry)
    trees_by_language = {}

    try:
        candidates = list(discover_candidate_sources(root))
    except OSError as error:
        result.errors.append(
            ScanError(str(root), str(error))
        )
        return _finalize_coverage(result)

    for path in candidates:
        language = source_language(path)
        counts = _coverage_counts(result, path)

        counts["candidate_files"] += 1
        result.coverage.candidate_files += 1

        capability = registry.get(language)

        if capability is None or not capability.eligible(path):
            counts["unsupported_files"] += 1
            result.coverage.unsupported_files += 1
            continue

        if language == "python":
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

            tree = capability.analyzer.parse(path)

            trees_by_language.setdefault(
                language, {}
            )[path] = tree

        except (OSError, SyntaxError, UnicodeError, LookupError) as error:
            result.errors.append(
                ScanError(str(path), str(error))
            )

    for language, trees in trees_by_language.items():
        analyzer = registry[language].analyzer

        try:
            context = analyzer.prepare(root, trees)

        except (OSError, SyntaxError, UnicodeError, LookupError) as error:
            for path in trees:
                result.errors.append(
                    ScanError(str(path), str(error))
                )
            continue

        for path, tree in trees.items():
            try:
                output = analyzer.analyze(
                    tree, path, context
                )

                if isinstance(output, AnalyzerResult):
                    result.findings.extend(output.findings)
                    result.observations.extend(output.observations)
                else:
                    result.findings.extend(output)

                if language == "python":
                    result.files_analyzed += 1

                _coverage_counts(
                    result, path
                )["analyzed_files"] += 1

                result.active_rules.extend(
                    analyzer.rule_ids
                )

                result.analyzer_limitations.extend(
                    analyzer.limitations
                )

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

    result.observations.sort(
        key=lambda item: (
            item.file,
            item.line,
            item.column,
            item.rule_id,
        )
    )

    return _finalize_coverage(result)
