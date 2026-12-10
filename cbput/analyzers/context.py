"""Conservative cross-language remediation evidence."""

import ast
import re
from dataclasses import replace

from cbput.models import Finding


def named_assignments(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    yield target.id, node.value


def literal_id_collections(tree):
    collections = {}

    for name, value in named_assignments(tree):
        if not isinstance(value, (ast.List, ast.Tuple)):
            continue

        if value.elts and all(
            isinstance(item, ast.Constant)
            and isinstance(item.value, str)
            for item in value.elts
        ):
            collections[name] = {
                item.value for item in value.elts
            }

    return collections


def generated_label_collections(tree, collections):
    """Find dictionaries mapping element IDs to label data."""
    candidates = set()

    for node in ast.walk(tree):
        if not isinstance(node, ast.DictComp):
            continue

        if len(node.generators) != 1:
            continue

        generator = node.generators[0]

        if not isinstance(generator.target, ast.Name):
            continue

        if not isinstance(generator.iter, ast.Name):
            continue

        if not isinstance(node.key, ast.Name):
            continue

        if node.key.id != generator.target.id:
            continue

        if generator.ifs:
            continue

        if not isinstance(node.value, ast.Subscript):
            continue

        references = {
            item.id for item in ast.walk(node.value)
            if isinstance(item, ast.Name)
        }

        if generator.target.id not in references:
            continue

        if generator.iter.id in collections:
            candidates.add(generator.iter.id)

    return candidates


def bound_javascript(tree):
    """Identify literal JavaScript passed to event handlers."""
    scripts = {
        name: value.value
        for name, value in named_assignments(tree)
        if isinstance(value, ast.Constant)
        and isinstance(value.value, str)
    }

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue

        if not isinstance(node.func, ast.Attribute):
            continue

        if node.func.attr not in {
            "change", "input", "load", "click", "then"
        }:
            continue

        keywords = {
            item.arg: item.value
            for item in node.keywords
            if item.arg is not None
        }

        js = keywords.get("js")
        inputs = keywords.get("inputs")

        if not isinstance(inputs, (ast.List, ast.Tuple)):
            continue

        if not inputs.elts:
            continue

        if isinstance(js, ast.Name):
            script = scripts.get(js.id, "")
        elif isinstance(js, ast.Constant):
            script = js.value
        else:
            continue

        if isinstance(script, str):
            yield node.lineno, script


def has_mapped_aria_assignment(script):
    """Recognize a limited mapped-label JavaScript pattern."""
    pattern = (
        r"for\s*\(\s*(?:const|let)\s*"
        r"\[\s*(\w+)\s*,\s*(\w+)\s*\]"
        r"\s+of\s+Object\.entries\s*\("
    )

    for match in re.finditer(pattern, script):
        element_id, label = match.groups()

        id_pattern = (
            r"document\.getElementById\s*\(\s*"
            + re.escape(element_id)
            + r"\s*\)"
        )

        label_pattern = (
            r"\.setAttribute\s*\(\s*"
            r"['\"]aria-label['\"]\s*,\s*"
            + re.escape(label)
            + r"\s*\)"
        )

        remaining = script[match.end():]

        if (
            re.search(id_pattern, remaining)
            and re.search(label_pattern, remaining)
        ):
            return True

    return False


def apply_context(tree, findings):
    collections = literal_id_collections(tree)
    candidates = generated_label_collections(
        tree, collections
    )

    script_lines = [
        line for line, script in bound_javascript(tree)
        if has_mapped_aria_assignment(script)
    ]

    if not candidates or not script_lines:
        return findings

    # Multiple candidate collections are ambiguous.
    if len(candidates) != 1:
        return findings

    collection = next(iter(candidates))
    element_ids = collections[collection]

    updated = []

    for finding in findings:
        if (
            finding.rule_id == "CBPUT-GR001"
            and finding.element_id
            and finding.element_id in element_ids
        ):
            finding = replace(
                finding,
                remediation_status="evidence_detected",
                evidence=(
                    f"Element ID occurs in {collection}; "
                    "a generated label mapping and an "
                    "event-bound JavaScript ARIA assignment "
                    "pattern were identified. "
                    f"Event binding lines: {script_lines}. "
                    "Complete data flow and runtime behavior "
                    "remain unverified."
                ),
            )

        updated.append(finding)

    return updated
