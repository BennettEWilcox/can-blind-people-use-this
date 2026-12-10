"""Generate conservative, reviewable label corrections."""
import ast
from collections import Counter
from dataclasses import replace
import io
import tokenize
import unicodedata
from hashlib import sha256
from pathlib import Path
from cbput.analyzers.python import analyze_python
from cbput.correction_eligibility import eligible_label_node
from cbput.remediation import RemediationProposal, SourceEdit
from cbput.rules.gradio import has_readable_text
from cbput.source_locations import node_byte_range
from cbput.source_edits import SourceEditError, preview_edits
from cbput.source_validation import validate_python

def generate_label_correction(source, finding, approved_name, *, imported_bindings=None):
    """Generate a proposal without modifying source files."""
    def manual(reason):
        return RemediationProposal(finding=finding, strategy="manual_review", confidence="low", disposition="manual_review", rationale=reason)
    if not isinstance(approved_name, str) or approved_name != approved_name.strip() or not has_readable_text(approved_name) or any(unicodedata.category(c)[0] == "C" or unicodedata.category(c) in {"Zl", "Zp"} for c in approved_name):
        return manual("An explicitly approved, readable replacement label is required.")
    try:
        tree = ast.parse(source, filename=finding.file)
        baseline = analyze_python(tree, Path(finding.file), imported_bindings)
        if finding not in baseline:
            return manual("Finding could not be independently reproduced.")
        label, reason = eligible_label_node(tree, finding, imported_bindings)
        if label is None:
            return manual(reason)
        start, end = node_byte_range(source, label)
        original = source[start:end]
        tokens = [t for t in tokenize.tokenize(io.BytesIO(original).readline) if t.type not in {tokenize.ENCODING, tokenize.NEWLINE, tokenize.NL, tokenize.ENDMARKER}]
        if len(tokens) != 1 or tokens[0].type not in {tokenize.STRING, tokenize.NAME}:
            return manual("Compound literals require manual review.")
        if b"\n" in original or b"\r" in original:
            return manual("Multiline literals require manual review.")
        edit = SourceEdit(file=finding.file, start=start, end=end, original=original, replacement=repr(approved_name).encode("utf-8"), source_sha256=sha256(source).hexdigest())
    except (SyntaxError, UnicodeError, ValueError, LookupError, tokenize.TokenError) as error:
        return manual(f"Source correction could not be established: {error}")
    try:
        corrected = preview_edits(source, (edit,), file=finding.file)
        validate_python(source, corrected, finding.file)
        remaining = analyze_python(ast.parse(corrected, filename=finding.file), Path(finding.file), imported_bindings)
        if any(f.rule_id == finding.rule_id and f.line == finding.line and f.column == finding.column for f in remaining):
            return manual("Targeted finding remains after correction.")
        delta = len(edit.replacement) - len(edit.original)
        expected = Counter(replace(item, column=item.column + delta) if item.line == label.end_lineno and item.column > label.end_col_offset else item for item in baseline if item != finding)
        if Counter(remaining) != expected:
            return manual("Correction changes unrelated accessibility findings.")
    except (SyntaxError, UnicodeError, ValueError, LookupError) as error:
        return manual(f"Correction preview failed validation: {error}")
    return RemediationProposal(finding=finding, strategy="replace_visible_label", confidence="high", disposition="patch_candidate", rationale="Replace the direct literal with the explicitly approved label.", proposed_name=approved_name, risks=("Visible button text and layout may change.", "Project import provenance and runtime behavior require verification."), edits=(edit,), verification=("Validate corrected Python source.", "Repeat accessibility analysis.", "Verify rendered accessible name and visual layout.", "Verify keyboard interaction and callback behavior."))
