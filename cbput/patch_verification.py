"""Apply an explicitly approved patch only to a disposable snapshot copy."""

from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import os
import shutil
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from cbput.review_patch import ReviewPatch, generate_review_patch
from cbput.scanner import scan_path
from cbput.source_edits import SourceEditError


@dataclass(frozen=True)
class PatchVerification:
    patch_sha256: str
    findings_before: int
    findings_after: int
    files_checked: int


def _key(finding, file):
    # The proposal gate has already checked exact finding locations, including
    # byte offsets. This independent scan compares source observations by line.
    return (file, finding.line, finding.rule_id, finding.severity, finding.confidence,
            finding.message, finding.impact, finding.remediation, finding.standard,
            finding.element_id, finding.remediation_status, finding.evidence)


def _scan(root):
    result = scan_path(root)
    if result.errors:
        raise SourceEditError("Independent source scan reported errors.")
    return result


def verify_patch_in_copy(analysis, selected, patch: ReviewPatch, *, approved_patch_sha256, destination=None):
    """Apply in scratch, independently rescan, and optionally export a new source copy."""
    if approved_patch_sha256 != patch.sha256:
        raise SourceEditError("Explicit approval of the exact review patch hash is required.")
    if generate_review_patch(analysis, selected, approved_name=patch.name) != patch:
        raise SourceEditError("The reviewed patch could not be reproduced from the current analysis.")

    if destination is not None:
        destination = Path(destination).expanduser()
        if destination.exists() or destination.is_symlink():
            raise SourceEditError("The disposable destination must not already exist.")
        destination = destination.resolve()
        if destination.is_relative_to(analysis.snapshot.root.resolve()):
            raise SourceEditError("The disposable destination must be outside the source checkout.")
        if not destination.parent.is_dir():
            raise SourceEditError("The disposable destination parent must already exist.")

    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update({"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull})
    try:
        with TemporaryDirectory() as scratch:
            root = Path(scratch).resolve()
            env["GIT_CEILING_DIRECTORIES"] = str(root.parent)
            for source in analysis.snapshot.sources:
                target = root / source.file
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(source.content)

            before = _scan(root)
            target_finding = selected.finding
            exact = [finding for finding in before.findings
                     if Path(finding.file).relative_to(root).as_posix() == target_finding.file
                     and finding.column == target_finding.column
                     and _key(finding, target_finding.file) == _key(target_finding, target_finding.file)]
            if len(exact) != 1:
                raise SourceEditError("Independent source scan did not reproduce the selected finding.")
            for options in (["--check"], []):
                applied = subprocess.run(
                    ["git", "apply", "--whitespace=error", *options, "-"],
                    input=patch.content, cwd=root, env=env, capture_output=True, check=False, timeout=15,
                )
                if applied.returncode:
                    raise SourceEditError("Git rejected the approved patch in the disposable copy.")

            expected_files = {source.file: source.fingerprint for source in analysis.snapshot.sources}
            expected_files[patch.file] = patch.corrected_sha256
            actual_files = {
                file.relative_to(root).as_posix(): sha256(file.read_bytes()).hexdigest()
                for file in root.rglob("*") if file.is_file()
            }
            if actual_files != expected_files:
                raise SourceEditError("The disposable copy does not match the expected post-patch bytes.")

            after = _scan(root)
            expected_findings = Counter(_key(item, Path(item.file).relative_to(root).as_posix())
                                        for item in before.findings if item is not exact[0])
            actual_findings = Counter(_key(item, Path(item.file).relative_to(root).as_posix())
                                      for item in after.findings)
            if expected_findings != actual_findings:
                raise SourceEditError("Independent rescan detected an unexpected change to findings.")
            if destination is not None:
                shutil.copytree(root, destination)
            return PatchVerification(patch.sha256, len(before.findings), len(after.findings), len(actual_files))
    except (OSError, subprocess.SubprocessError) as error:
        raise SourceEditError(f"Disposable verification failed: {error}") from error
