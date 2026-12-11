"""Generate reviewable corrections from verified project snapshots."""
import ast
from collections import Counter
from dataclasses import replace
from cbput.project_snapshot import capture_project
from cbput.source_edits import preview_edits
from cbput.correction_eligibility import eligible_label_node
from cbput.analyzers.imports import ProjectImports
from cbput.analyzers.callback_behavior import investigate_control
from cbput.name_recommendation import recommend_name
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


def generate_recommended_project_correction(analysis, selected, *, approved_name=None):
    """Bridge a reproduced source recommendation to the existing preview gate."""

    def manual(reason, name=""):
        return RemediationProposal(
            finding=selected.finding,
            strategy="manual_review",
            confidence="low",
            disposition="manual_review",
            rationale=reason,
            proposed_name=name,
        )

    snapshot = analysis.snapshot
    if selected not in analysis.findings:
        return manual("Finding is not part of the project analysis.")
    try:
        if capture_project(snapshot.root) != snapshot:
            return manual("Project source snapshot is stale.")
        if analyze_snapshot(snapshot).findings != analysis.findings:
            return manual("Project analysis could not be independently reproduced.")
        trees = {snapshot.root / source.file: ast.parse(source.content, filename=source.file)
                 for source in snapshot.sources}
        path = snapshot.root / selected.finding.file
        imports = ProjectImports(snapshot.root, trees)
        tree = trees[path]
        behavior = investigate_control(tree, selected.finding, imports.framework_bindings(path, tree))
        if behavior is None:
            return manual("Control behavior could not be established.")
        recommendation = recommend_name(behavior)
        if recommendation.disposition != "recommend" or recommendation.name is None:
            return manual(recommendation.reason)
        if capture_project(snapshot.root) != snapshot:
            return manual("Project source changed during recommendation.")
        if approved_name != recommendation.name:
            return manual("Explicit approval of the current recommendation is required.", recommendation.name)
        return generate_project_correction(analysis, selected, approved_name)
    except (OSError, SourceEditError, SyntaxError, UnicodeError, LookupError, ValueError) as error:
        return manual(f"Recommendation could not be reproduced: {error}")
