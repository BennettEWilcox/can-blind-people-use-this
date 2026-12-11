"""Build and validate coordinated source edits in a private disposable store."""

from collections import defaultdict
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from hashlib import sha256
import json
import os
import re
from pathlib import Path, PurePosixPath, PureWindowsPath
import shutil
import stat
import tempfile
import unicodedata

from cbput.remediation import SourceEdit
from cbput.source_edits import SourceEditError, preview_edits
from cbput.source_validation import DEFAULT_MAX_SOURCE_BYTES, validate_python


_MAX_FILES = 10000
_MAX_BYTES = 100 * 1024 * 1024


@dataclass(frozen=True)
class TransactionFile:
    path: str
    mode: int
    before: bytes
    after: bytes


@dataclass(frozen=True)
class CorrectionTransaction:
    files: tuple[TransactionFile, ...]
    validation_checks: tuple[str, ...]

    @property
    def manifest(self):
        entries = [
            [file.path, file.mode, sha256(file.before).hexdigest(), sha256(file.after).hexdigest()]
            for file in self.files
        ]
        return json.dumps(
            {"schema": 1, "files": entries, "validation_checks": self.validation_checks},
            sort_keys=True, separators=(",", ":"),
        ).encode("utf-8")

    @property
    def sha256(self):
        return sha256(self.manifest).hexdigest()


@dataclass(frozen=True)
class AcceptedCorrection:
    checkout: Path
    acceptance_record: Path
    transaction_sha256: str


def _check_paths(paths):
    keys = {}
    reserved = re.compile(r"(?i:CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[1-9¹²³])")
    for path in paths:
        posix, windows = PurePosixPath(path), PureWindowsPath(path)
        if (not posix.parts or path != posix.as_posix() or posix.is_absolute()
                or windows.drive or windows.root or "\\" in path
                or any(part in {".", ".."} or part.casefold() == ".git"
                       or part.endswith((" ", ".")) or reserved.fullmatch(part.split(".", 1)[0])
                       for part in posix.parts)
                or any(ord(character) < 32 or character in '<>:"|?*' for character in path)):
            raise SourceEditError(f"Invalid transaction path: {path!r}")
        for index in range(1, len(posix.parts) + 1):
            prefix = "/".join(posix.parts[:index])
            normalized = unicodedata.normalize("NFC", prefix).casefold()
            if keys.setdefault(normalized, prefix) != prefix:
                raise SourceEditError(f"Case or normalization collision: {path!r}")
    if any(any(parent.as_posix() in paths for parent in PurePosixPath(path).parents) for path in paths):
        raise SourceEditError("A transaction file also appears as a directory.")


def _read_file(root_fd, path):
    parts = PurePosixPath(path).parts
    descriptor = os.dup(root_fd)
    try:
        for part in parts[:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=descriptor)
            os.close(descriptor)
            descriptor = child
        file_fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=descriptor)
        with os.fdopen(file_fd, "rb") as stream:
            start = os.fstat(stream.fileno())
            if not stat.S_ISREG(start.st_mode) or start.st_nlink != 1:
                raise SourceEditError(f"Expected a regular, unshared file: {path}")
            content = stream.read(DEFAULT_MAX_SOURCE_BYTES + 1)
            end = os.fstat(stream.fileno())
            if (len(content) > DEFAULT_MAX_SOURCE_BYTES
                    or (start.st_size, start.st_mtime_ns, start.st_ctime_ns)
                    != (end.st_size, end.st_mtime_ns, end.st_ctime_ns)):
                raise SourceEditError(f"File exceeds size limit or changed while reading: {path}")
            mode = stat.S_IMODE(start.st_mode)
            if mode & 0o7000:
                raise SourceEditError(f"Special permission bits are unsupported: {path}")
            return content, mode
    finally:
        os.close(descriptor)


def _read_scope(root, paths):
    if not hasattr(os, "O_NOFOLLOW") or os.open not in os.supports_dir_fd:
        raise SourceEditError("This platform lacks safe descriptor-relative file access.")
    root_fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        files = {}
        total = 0
        for path in paths:
            content, mode = _read_file(root_fd, path)
            total += len(content)
            if total > _MAX_BYTES:
                raise SourceEditError("Transaction exceeds the total byte limit.")
            files[path] = content, mode
        return files
    finally:
        os.close(root_fd)


def prepare_transaction(root, paths, edits: tuple[SourceEdit, ...], *, validation_checks):
    """Preview edits against an explicitly enumerated read and write scope."""
    paths = tuple(paths)
    if not paths or len(paths) > _MAX_FILES or len(set(paths)) != len(paths):
        raise SourceEditError("A bounded unique file scope is required.")
    path_set = set(paths)
    _check_paths(path_set)
    checks = tuple(validation_checks)
    if not checks or any(not name.strip() for name in checks) or len(set(checks)) != len(checks):
        raise SourceEditError("Unique required validation checks must be specified.")
    by_file = defaultdict(list)
    for edit in edits:
        if edit.file not in path_set:
            raise SourceEditError("Edit is outside the declared file scope.")
        by_file[edit.file].append(edit)
    if not by_file:
        raise SourceEditError("Transaction contains no edits.")
    try:
        captured = _read_scope(root, sorted(paths))
    except OSError as error:
        raise SourceEditError(f"Could not capture transaction scope: {error}") from error
    files = []
    for path, (before, mode) in captured.items():
        group = by_file.get(path)
        if group and len(before) + sum(len(edit.replacement) - len(edit.original)
                                      for edit in group) > DEFAULT_MAX_SOURCE_BYTES:
            raise SourceEditError(f"Corrected file exceeds size limit: {path}")
        after = preview_edits(before, tuple(group), file=path) if group else before
        if group and path.endswith(".py"):
            validate_python(before, after, path)
        files.append(TransactionFile(path, mode, before, after))
    if sum(len(file.after) for file in files) > _MAX_BYTES or all(file.before == file.after for file in files):
        raise SourceEditError("Transaction exceeds the byte limit or produces no change.")
    return CorrectionTransaction(tuple(files), checks)


def _verify_scope(root, transaction, *, corrected):
    expected = {file.path: (file.after if corrected else file.before, file.mode)
                for file in transaction.files}
    if _read_scope(root, expected) != expected:
        raise SourceEditError("Transaction file content or mode changed.")
    if corrected:
        expected_directories = {parent.as_posix() for path in expected
                                for parent in PurePosixPath(path).parents if parent.parts}
        actual = {path.relative_to(root).as_posix() for path in root.rglob("*")}
        if actual != set(expected) | expected_directories:
            raise SourceEditError("Staged checkout contains unexpected paths.")


def stage_and_accept(root, store, transaction, *, approved_sha256,
                     validators: Mapping[str, Callable[[Path], bool]]):
    """Accept only a fully validated stage, never writing to the baseline."""
    if not hasattr(os, "getuid") or not hasattr(os, "O_NOFOLLOW") or os.open not in os.supports_dir_fd:
        raise SourceEditError("This platform lacks safe disposable staging primitives.")
    if approved_sha256 != transaction.sha256:
        raise SourceEditError("Approval of the exact transaction manifest is required.")
    if set(validators) != set(transaction.validation_checks):
        raise SourceEditError("Required validators do not match the approved manifest.")
    root, store = Path(root), Path(store)
    if root.is_symlink() or store.is_symlink():
        raise SourceEditError("Symbolic-link roots are unsupported.")
    root, store = root.resolve(strict=True), store.resolve(strict=True)
    info = store.stat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) & 0o077 or store.is_relative_to(root)):
        raise SourceEditError("Use a private, user-owned store outside the baseline.")
    paths = [file.path for file in transaction.files]
    _check_paths(set(paths))
    if len(set(paths)) != len(paths):
        raise SourceEditError("Transaction includes duplicate file paths.")
    container = None
    record = None
    try:
        _verify_scope(root, transaction, corrected=False)
        container = Path(tempfile.mkdtemp(prefix="correction-", dir=store))
        stage = container / "checkout"
        stage.mkdir()
        for file in transaction.files:
            target = stage / file.path
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(file.after)
                stream.flush()
                os.fchmod(stream.fileno(), file.mode)
                os.fsync(stream.fileno())
        _verify_scope(stage, transaction, corrected=True)
        for name in transaction.validation_checks:
            if validators[name](stage) is not True:
                raise SourceEditError(f"Required transaction validation failed: {name}")
            _verify_scope(stage, transaction, corrected=True)
        _verify_scope(root, transaction, corrected=False)
        pending = container / "pending"
        record = container / "accepted.json"
        with pending.open("xb") as stream:
            stream.write(transaction.manifest)
            stream.flush()
            os.fsync(stream.fileno())
        # A same-directory hard link publishes the complete record without overwriting.
        os.link(pending, record, follow_symlinks=False)
        return AcceptedCorrection(stage, record, transaction.sha256)
    except OSError as error:
        raise SourceEditError(f"Disposable transaction failed: {error}") from error
    finally:
        if container is not None and (record is None or not record.is_file()):
            shutil.rmtree(container)
