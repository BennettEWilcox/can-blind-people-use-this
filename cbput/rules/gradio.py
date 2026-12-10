"""Static accessibility rules for Gradio interfaces."""

import ast
import unicodedata
from pathlib import Path

from cbput.models import Finding
from cbput.analyzers.scope import ScopeIndex
from cbput.analyzers.components import (
    button_subclasses,
    literal_assignments,
    literal_label,
)


RULE_ID = "CBPUT-GR001"


def has_readable_text(value: str) -> bool:
    """Recognize Unicode letters and numbers."""
    return any(
        unicodedata.category(char)[0] in {"L", "N"}
        for char in value
    )


def analyze_gradio(
    tree: ast.Module,
    path: Path,
    imported_bindings=None,
) -> list[Finding]:

    scopes = ScopeIndex(tree, imported_bindings)

    findings = []
    subclasses = (
        button_subclasses(tree, scopes)
        if not scopes.root.bindings.get("*")
        else {}
    )
    assignments = literal_assignments(tree)

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue

        confidence = None

        if isinstance(node.func, ast.Attribute):
            if (
                node.func.attr == "Button"
                and isinstance(node.func.value, ast.Name)
            ):
                module = node.func.value.id

                binding = scopes.resolve(module, node)

                if binding == "gradio_module":
                    confidence = "high"
                elif (
                    binding == "unbound"
                    and module in {"gr", "gradio"}
                ):
                    confidence = "low"

        elif isinstance(node.func, ast.Name):
            kind, definition, _ = scopes.binding(
                node.func.id, node
            )

            if kind == "gradio_button":
                confidence = "high"
            elif (
                definition is not None
                and subclasses.get(node.func.id) is definition
                and definition.lineno < node.lineno
            ):
                confidence = "high"

        if confidence is None:
            continue

        keywords = {
            item.arg: item.value
            for item in node.keywords
            if item.arg is not None
        }

        value = keywords.get("value")

        if value is None and node.args:
            value = node.args[0]

        value = literal_label(value, scopes, assignments)

        if not isinstance(value, ast.Constant):
            continue

        if value.value is None:
            label = ""
        elif isinstance(value.value, str):
            label = value.value
        else:
            continue

        if has_readable_text(label):
            continue

        element = keywords.get("elem_id")
        element_id = ""

        if (
            isinstance(element, ast.Constant)
            and isinstance(element.value, str)
        ):
            element_id = element.value

        message = (
            "Button has an empty or symbol-only "
            "visible label."
        )

        if element_id:
            message += f" Element ID: {element_id}."

        if confidence == "low":
            message += (
                " Gradio framework identity is inferred."
            )

        findings.append(
            Finding(
                rule_id=RULE_ID,
                file=str(path),
                line=node.lineno,
                column=node.col_offset + 1,
                severity="warning",
                confidence=confidence,
                message=message,
                impact=(
                    "Screen reader users may hear only "
                    "a symbol or generic button announcement "
                    "without understanding the action."
                ),
                remediation=(
                    "Provide descriptive button text or "
                    "a supported accessible naming mechanism. "
                    "Check whether JavaScript or another "
                    "component supplies an accessible name. "
                    "Verify the rendered control with "
                    "a screen reader."
                ),
                standard="WCAG 4.1.2 Name, Role, Value",
                element_id=element_id,
            )
        )

    return findings
