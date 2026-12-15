"""Plan bounded edits to static spacing utilities from independently reviewed evidence."""

from dataclasses import dataclass
from hashlib import sha256
from math import isfinite
import re

from cbput.correction_transaction import prepare_transaction
from cbput.remediation import SourceEdit
from cbput.review_patch import render_source_patch
from cbput.source_edits import SourceEditError

# Only literal utility tokens are supported. Variant or competing geometry is
# checked separately in the independently reviewed source and layout evidence.
_UTIL = re.compile(rb"gap(?:-x)?-[0-9]+(?:\.[0-9]+)?")
_CLASS = re.compile(rb"""(?:className|class)\s*=\s*(["'])([^"'<>\r\n]*)\1""")


@dataclass(frozen=True)
class SpacingPair:
    """Measured adjacent targets in one nonwrapping horizontal row."""

    left_width: float
    left_height: float
    right_width: float
    right_height: float
    center_distance: float

    @property
    def required_increase(self):
        values = (self.left_width, self.left_height, self.right_width,
                  self.right_height, self.center_distance)
        if any(not isfinite(value) or value <= 0 for value in values):
            raise SourceEditError("Invalid target geometry.")
        if min(values[:2]) >= 24 or min(values[2:4]) >= 24:
            raise SourceEditError("This planner supports pairs of undersized targets only.")
        if self.center_distance < (self.left_width + self.right_width) / 2:
            raise SourceEditError("Target rectangles overlap.")
        return max(0, 24 - self.center_distance)


@dataclass(frozen=True)
class SpacingDeclaration:
    file: str
    source_sha256: str
    attribute_start: int
    attribute_end: int
    ownership_count: int
    # Set only after reviewing the complete source-to-runtime correlation.
    static_exclusive_layout: bool


@dataclass(frozen=True)
class SpacingObservation:
    context: str
    observed_gap: float
    independently_tested_gap: float
    # True only when unrelated targets, accessible properties and layout
    # constraints were checked in this exact trial context.
    preserves_context: bool
    pairs: tuple[SpacingPair, ...]


def prepare_spacing_correction(root, declaration, observations, utilities, artifacts):
    """Return an exact review patch and existing disposable transaction.

    The caller supplies independently qualified scope and measurements.
    Utilities maps supported literal utility tokens to resolved CSS px.
    Artifacts maps stylesheet, dependencies, baseline and trial to
    (project-relative path, independently recorded SHA-256) pairs.
    """
    required = {"stylesheet", "dependencies", "baseline", "trial"}
    if set(artifacts) != required or len({path for path, _ in artifacts.values()}) != len(required):
        raise SourceEditError("Distinct stylesheet, dependency, baseline and trial evidence is required.")
    if declaration.ownership_count != 1 or declaration.static_exclusive_layout is not True:
        raise SourceEditError("Spacing declaration ownership or static layout is unresolved.")
    if not observations or len(set(item.context for item in observations)) != len(observations):
        raise SourceEditError("Unique, independently tested contexts are required.")
    gap = observations[0].observed_gap
    if not isfinite(gap) or gap < 0:
        raise SourceEditError("Invalid computed spacing.")
    for item in observations:
        if (not item.context.strip() or item.observed_gap != gap or not item.pairs
                or item.preserves_context is not True or not isfinite(item.independently_tested_gap)):
            raise SourceEditError("Mixed or unverified layout states.")
        for pair in item.pairs:
            if pair.center_distance != (pair.left_width + pair.right_width) / 2 + gap:
                raise SourceEditError("Measured centers are inconsistent with exclusive gap ownership.")
    deficit = max(pair.required_increase for item in observations for pair in item.pairs)
    if deficit <= 0:
        raise SourceEditError("No demonstrated spacing deficiency.")
    source_path = declaration.file
    # Capture the source via the same descriptor-relative, no-follow reader
    # used for transaction validation, before inspecting a byte span.
    from cbput.correction_transaction import _check_paths, _read_scope

    paths = [source_path, *(path for path, _ in artifacts.values())]
    if len(set(paths)) != len(paths):
        raise SourceEditError("Evidence paths must differ from the editable source.")
    _check_paths(paths)
    try:
        source, _ = _read_scope(root, (source_path,))[source_path]
    except OSError as error:
        raise SourceEditError(f"Could not read spacing declaration: {error}") from error
    if sha256(source).hexdigest() != declaration.source_sha256:
        raise SourceEditError("Spacing source fingerprint mismatch.")
    start, end = declaration.attribute_start, declaration.attribute_end
    if not 0 <= start < end <= len(source):
        raise SourceEditError("Invalid literal class span.")
    match = _CLASS.fullmatch(source[start:end])
    if match is None:
        raise SourceEditError("Expected a static class attribute.")
    tokens = tuple(re.finditer(rb"\S+", match[2]))
    if any(b"[" in token[0] or b"]" in token[0] for token in tokens):
        raise SourceEditError("Arbitrary classes may override the reviewed static layout.")
    gaps = [token for token in tokens if b"gap-" in token[0]]
    if len(gaps) != 1 or not _UTIL.fullmatch(gaps[0][0]):
        raise SourceEditError("Expected one nonvariant spacing utility.")
    token, = gaps
    current = token[0]
    if utilities.get(current) != gap:
        raise SourceEditError("Source utility does not explain computed spacing.")
    axis = current.rsplit(b"-", 1)[0]
    candidates = sorted((value, name) for name, value in utilities.items()
                        if _UTIL.fullmatch(name) and name.rsplit(b"-", 1)[0] == axis
                        and isfinite(value) and value >= gap + deficit)
    if not candidates:
        raise SourceEditError("No supported spacing utility meets the measured deficit.")
    value, replacement = candidates[0]
    if (len(candidates) > 1 and candidates[1][0] == value
            or any(item.independently_tested_gap != value for item in observations)):
        raise SourceEditError("Smallest supported spacing is ambiguous or lacks independent qualification.")
    offset = start + match.start(2) + token.start()
    edit = SourceEdit(source_path, offset, offset + len(current), current, replacement,
                      declaration.source_sha256)
    transaction = prepare_transaction(root, paths, (edit,),
                                      validation_checks=("independent-spatial-acceptance",))
    snapshots = {file.path: file for file in transaction.files}
    for path, expected in artifacts.values():
        if sha256(snapshots[path].before).hexdigest() != expected:
            raise SourceEditError(f"Spacing evidence fingerprint mismatch: {path}")
    file = snapshots[source_path]
    return render_source_patch(source_path, file.before, file.after), transaction
