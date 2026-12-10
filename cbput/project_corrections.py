"""Generate reviewable corrections from verified project snapshots."""
import ast
from collections import Counter
from dataclasses import replace
from cbput.project_snapshot import capture_project
from cbput.source_edits import preview_edits
from cbput.correction_eligibility import eligible_label_node
from cbput.analyzers.imports import ProjectImports
from cbput.correction_generator import generate_label_correction
from cbput.project_analysis import analyze_snapshot
from cbput.remediation import RemediationProposal
from cbput.source_edits import SourceEditError

def generate_project_correction(analysis, selected, approved_name):
    """Reproduce project evidence before generating a correction."""
    finding = selected.finding
    def manual(reason):
        return RemediationProposal(finding=finding, strategy="manual_review", confidence="low", disposition="manual_review", rationale=reason)
    if selected not in analysis.findings:
        return manual("Finding is not part of the project analysis.")
    snapshot = analysis.snapshot
    try:
        if capture_project(snapshot.root) != snapshot:
            return manual("Project source snapshot is stale.")
        reproduced = analyze_snapshot(snapshot)
        if reproduced.findings != analysis.findings:
            return manual("Project analysis could not be independently reproduced.")
        matches = [source for source in snapshot.sources if source.file == finding.file]
        if len(matches) != 1:
            return manual("Unique source snapshot not established.")
        source = matches[0]
        if source.fingerprint != selected.source_sha256:
            return manual("Finding source fingerprint mismatch.")
        trees = {snapshot.root / item.file: ast.parse(item.content, filename=item.file) for item in snapshot.sources}
        imports = ProjectImports(snapshot.root, trees)
        path = snapshot.root / source.file
        bindings = imports.framework_bindings(path, trees[path])
        if not bindings:
            return manual("Project import context could not be established.")
        proposal = generate_label_correction(source.content, finding, approved_name, imported_bindings=bindings)
        if proposal.disposition != "patch_candidate":
            return proposal
        label, reason = eligible_label_node(trees[path], finding, bindings)
        if label is None:
            return manual(reason)
        corrected = preview_edits(source.content, proposal.edits, file=source.file)
        updated = replace(snapshot, sources=tuple(replace(item, content=corrected) if item.file == source.file else item for item in snapshot.sources))
        remaining = analyze_snapshot(updated)
        delta = len(corrected) - len(source.content)
        expected = Counter(replace(item.finding, column=item.finding.column + delta) if item.finding.file == finding.file and item.finding.line == label.end_lineno and item.finding.column > label.end_col_offset else item.finding for item in reproduced.findings if item != selected)
        if Counter(item.finding for item in remaining.findings) != expected:
            return manual("Correction changes unrelated project accessibility findings.")
        if capture_project(snapshot.root) != snapshot:
            return manual("Project source changed during correction validation.")
        return proposal
    except (OSError, SourceEditError, SyntaxError, UnicodeError, LookupError, ValueError) as error:
        return manual(f"Project correction validation failed: {error}")
