"""Read-only snapshots of discovered project source files."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from cbput.scanner import discover_sources
from cbput.models import Finding
from cbput.source_validation import resolve_source, DEFAULT_MAX_SOURCE_BYTES
from cbput.source_edits import SourceEditError

@dataclass(frozen=True)
class SourceSnapshot:
    file: str
    content: bytes

    @property
    def fingerprint(self):
        return sha256(self.content).hexdigest()

@dataclass(frozen=True)
class ProjectSnapshot:
    root: Path
    sources: tuple[SourceSnapshot, ...]

def capture_project(root, *, max_source_bytes=DEFAULT_MAX_SOURCE_BYTES, max_total_bytes=100 * 1024 * 1024, max_files=10000):
    """Capture bounded source bytes without executing project code."""
    if any(type(limit) is not int or limit <= 0 for limit in (max_source_bytes, max_total_bytes, max_files)):
        raise SourceEditError("Snapshot limits must be positive integers.")
    root = Path(root).expanduser()
    if root.is_symlink() or not root.is_dir():
        raise SourceEditError("Invalid project root.")
    root = root.resolve(strict=True)
    sources = []
    total = 0
    for path in discover_sources(root):
        if len(sources) >= max_files:
            raise SourceEditError("Project exceeds source file count limit.")
        file = path.relative_to(root).as_posix()
        target = resolve_source(root, file)
        limit = min(max_source_bytes, max_total_bytes - total)
        with target.open("rb") as stream:
            content = stream.read(limit + 1)
        if len(content) > limit:
            raise SourceEditError("Project snapshot size limit exceeded.")
        total += len(content)
        sources.append(SourceSnapshot(file, content))
    if not sources:
        raise SourceEditError("No supported project source files discovered.")
    return ProjectSnapshot(root, tuple(sorted(sources, key=lambda item: item.file)))

@dataclass(frozen=True)
class SnapshotFinding:
    finding: Finding
    source_sha256: str

    def __post_init__(self):
        if len(self.source_sha256) != 64 or any(c not in "0123456789abcdef" for c in self.source_sha256):
            raise SourceEditError("Invalid finding source fingerprint.")

def bind_finding(source: SourceSnapshot, finding: Finding) -> SnapshotFinding:
    """Associate a finding with the source bytes analyzed."""
    if source.file != finding.file:
        raise SourceEditError("Finding does not belong to the source snapshot.")
    return SnapshotFinding(finding, source.fingerprint)
