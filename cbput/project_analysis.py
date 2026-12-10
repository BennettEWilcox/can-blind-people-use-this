"""Analyze captured project source without executing it."""
import ast
from dataclasses import dataclass
from pathlib import Path
from cbput.analyzers.imports import ProjectImports
from cbput.analyzers.python import analyze_python
from cbput.project_snapshot import ProjectSnapshot, SnapshotFinding, bind_finding
from cbput.source_edits import SourceEditError

@dataclass(frozen=True)
class ProjectAnalysis:
    snapshot: ProjectSnapshot
    findings: tuple[SnapshotFinding, ...]

def analyze_snapshot(snapshot: ProjectSnapshot) -> ProjectAnalysis:
    """Analyze the exact captured bytes with project import context."""
    trees = {}
    try:
        for source in snapshot.sources:
            path = snapshot.root / source.file
            trees[path] = ast.parse(source.content, filename=source.file)
        imports = ProjectImports(snapshot.root, trees)
        findings = []
        for source in snapshot.sources:
            path = snapshot.root / source.file
            tree = trees[path]
            bindings = imports.framework_bindings(path, tree)
            for finding in analyze_python(tree, Path(source.file), bindings):
                findings.append(bind_finding(source, finding))
    except (SyntaxError, UnicodeError, LookupError, ValueError) as error:
        raise SourceEditError(f"Project snapshot analysis failed: {error}") from error
    findings.sort(key=lambda item: (item.finding.file, item.finding.line, item.finding.column, item.finding.rule_id))
    return ProjectAnalysis(snapshot, tuple(findings))
