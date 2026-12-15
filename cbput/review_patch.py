"""Produce a reviewable Git patch from a validated naming recommendation."""

from dataclasses import dataclass
from hashlib import sha256
import os
from pathlib import Path, PurePosixPath
import subprocess
from tempfile import TemporaryDirectory

from cbput.project_corrections import generate_recommended_project_correction
from cbput.project_snapshot import capture_project
from cbput.source_edits import SourceEditError, preview_edits


@dataclass(frozen=True)
class ReviewPatch:
    file: str
    source_sha256: str
    corrected_sha256: str
    name: str
    content: bytes

    @property
    def sha256(self):
        return sha256(self.content).hexdigest()


def generate_review_patch(analysis, selected, *, approved_name):
    """Render the approved-name preview without writing to the source checkout."""
    proposal = generate_recommended_project_correction(analysis, selected, approved_name=approved_name)
    if proposal.disposition != "patch_candidate":
        raise SourceEditError(proposal.rationale)
    snapshot = analysis.snapshot
    source, = (item for item in snapshot.sources if item.file == proposal.finding.file)
    corrected = preview_edits(source.content, proposal.edits, file=source.file)

    content = render_source_patch(source.file, source.content, corrected)
    if capture_project(snapshot.root) != snapshot:
        raise SourceEditError("Project source changed while generating the patch.")

    return ReviewPatch(
        file=source.file,
        source_sha256=source.fingerprint,
        corrected_sha256=sha256(corrected).hexdigest(),
        name=proposal.proposed_name,
        content=content,
    )


def render_source_patch(file, original, corrected):
    """Use Git to render a change between two validated source snapshots."""
    path = PurePosixPath(file)
    if path.is_absolute() or not path.parts or ".." in path.parts or "\\" in file:
        raise SourceEditError("Patch path must be project-relative.")

    # Let Git encode paths, CRLF, and missing final newlines using its native
    # format. Only scratch copies are passed to the subprocess.
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update({"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull})
    try:
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            for prefix, content in (("a", original), ("b", corrected)):
                target = root / prefix / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)
            result = subprocess.run(
                ["git", "diff", "--no-index", "--no-prefix", "--no-color", "--no-ext-diff",
                 "--no-textconv", "--text", "--", f"a/{file}", f"b/{file}"],
                cwd=root, env=env, capture_output=True, check=False, timeout=15,
            )
        if result.returncode != 1 or not result.stdout.startswith(b"diff --git "):
            raise SourceEditError("Git did not produce a reviewable patch.")
    except (OSError, subprocess.SubprocessError) as error:
        raise SourceEditError(f"Patch generation failed: {error}") from error
    return result.stdout
