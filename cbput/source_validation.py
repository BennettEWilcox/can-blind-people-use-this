"""Read-only filesystem and Python source validation."""

import ast
import io
import tokenize
from pathlib import Path, PureWindowsPath

from cbput.remediation import SourceEdit
from cbput.source_edits import SourceEditError, preview_edits


DEFAULT_MAX_SOURCE_BYTES = 10 * 1024 * 1024


def resolve_source(root: Path, file: str) -> Path:
    """Resolve a project-relative Python source without symlinks."""
    relative = Path(file)
    windows = PureWindowsPath(file)
    if not file or relative.is_absolute() or windows.drive or windows.root or ".." in relative.parts or ".." in windows.parts or chr(92) in file:
        raise SourceEditError("Invalid project-relative source path.")
    if relative.suffix != ".py":
        raise SourceEditError("Only Python source files are supported.")
    if root.is_symlink() or not root.is_dir():
        raise SourceEditError("Invalid project root.")
    root = root.resolve(strict=True)
    target = root
    for part in relative.parts:
        target = target / part
        if target.is_symlink():
            raise SourceEditError("Symbolic links are not supported.")
    if not target.is_file() or not target.resolve(strict=True).is_relative_to(root):
        raise SourceEditError("Source is not a regular project file.")
    return target


def validate_python(source: bytes, corrected: bytes, file: str) -> None:
    """Check encoding and syntax without executing source code."""
    try:
        before = tokenize.detect_encoding(io.BytesIO(source).readline)[0]
        after = tokenize.detect_encoding(io.BytesIO(corrected).readline)[0]
        if before != after:
            raise SourceEditError("Source encoding changed.")
        source.decode(before)
        corrected.decode(after)
        ast.parse(source, filename=file)
        ast.parse(corrected, filename=file)
        compile(corrected, file, "exec", dont_inherit=True)
    except (SyntaxError, UnicodeError, LookupError, ValueError) as error:
        raise SourceEditError(f"Python source validation failed: {error}") from error


def preview_project_file(root: Path, file: str, edits: tuple[SourceEdit, ...], *, max_source_bytes: int = DEFAULT_MAX_SOURCE_BYTES) -> bytes:
    """Validate a proposed correction without modifying the project."""
    if max_source_bytes <= 0:
        raise SourceEditError("Source size limit must be positive.")
    try:
        target = resolve_source(root, file)
        with target.open("rb") as stream:
            source = stream.read(max_source_bytes + 1)
    except OSError as error:
        raise SourceEditError(f"Source read failed: {error}") from error
    if len(source) > max_source_bytes:
        raise SourceEditError("Source exceeds size limit.")
    projected_size = len(source) + sum(len(edit.replacement) - len(edit.original) for edit in edits)
    if projected_size > max_source_bytes:
        raise SourceEditError("Corrected source exceeds size limit.")
    corrected = preview_edits(source, edits, file=file)
    validate_python(source, corrected, file)
    return corrected
