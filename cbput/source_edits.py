"""Validate and preview source edits without filesystem writes."""

from hashlib import sha256

from cbput.remediation import SourceEdit


class SourceEditError(ValueError):
    """A proposed edit cannot safely be previewed."""


def preview_edits(source: bytes, edits: tuple[SourceEdit, ...], *, file: str) -> bytes:
    """Return corrected bytes after validating all proposed edits."""
    fingerprint = sha256(source).hexdigest()
    ordered = sorted(edits, key=lambda edit: (edit.start, edit.end))
    previous = None
    for edit in ordered:
        if edit.file != file:
            raise SourceEditError("Edit targets a different file.")
        if edit.source_sha256 != fingerprint:
            raise SourceEditError("Source fingerprint mismatch.")
        if edit.start < 0 or edit.end > len(source) or edit.end < edit.start:
            raise SourceEditError("Edit range is outside the source.")
        if source[edit.start:edit.end] != edit.original:
            raise SourceEditError("Original source bytes do not match.")
        if previous is not None:
            if edit.start < previous.end or edit.start == previous.start:
                raise SourceEditError("Overlapping or conflicting edits.")
        previous = edit
    parts = []
    cursor = 0
    for edit in ordered:
        parts.append(source[cursor:edit.start])
        parts.append(edit.replacement)
        cursor = edit.end
    parts.append(source[cursor:])
    return b"".join(parts)
