"""Command-line review of one explicitly selected source-level finding."""

from dataclasses import asdict
import json
from pathlib import Path

from cbput.patch_verification import verify_patch_in_copy
from cbput.project_analysis import analyze_snapshot
from cbput.project_corrections import generate_recommended_project_correction
from cbput.project_snapshot import capture_project
from cbput.review_patch import generate_review_patch
from cbput.source_edits import SourceEditError


def review_correction(args):
    if bool(args.apply_to_copy) != bool(args.approve_patch_sha256):
        raise SourceEditError("Applying to a copy requires both a new destination and the approved patch hash.")
    if (args.patch_output or args.apply_to_copy) and not args.approve_name:
        raise SourceEditError("Explicit approval of the proposed name is required.")
    analysis = analyze_snapshot(capture_project(Path(args.path)))
    findings = [
        bound for bound in analysis.findings
        if bound.finding.file == args.file and bound.finding.line == args.line
        and (args.column is None or bound.finding.column == args.column)
    ]
    if len(findings) != 1:
        raise SourceEditError("Select exactly one finding by project-relative file, line and, if needed, byte column.")
    selected = findings[0]
    finding = selected.finding
    result = {
        "file": finding.file,
        "line": finding.line,
        "column": finding.column,
        "validation_scope": "source only",
    }
    if args.patch_output or args.apply_to_copy:
        patch = generate_review_patch(analysis, selected, approved_name=args.approve_name)
        if args.patch_output:
            with args.patch_output.expanduser().open("xb") as stream:
                stream.write(patch.content)
            result["patch_output"] = str(args.patch_output)
        else:
            verification = verify_patch_in_copy(
                analysis, selected, patch,
                approved_patch_sha256=args.approve_patch_sha256, destination=args.apply_to_copy,
            )
            result["disposable_copy"] = str(args.apply_to_copy)
            result["verification"] = asdict(verification)
        result.update({
            "disposition": "patch_candidate",
            "proposed_name": patch.name,
            "patch_sha256": patch.sha256,
            "source_sha256": patch.source_sha256,
            "corrected_sha256": patch.corrected_sha256,
        })
    else:
        proposal = generate_recommended_project_correction(
            analysis, selected, approved_name=args.approve_name,
        )
        result.update({
            "disposition": proposal.disposition,
            "proposed_name": proposal.proposed_name,
            "reason": proposal.rationale,
        })
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0
