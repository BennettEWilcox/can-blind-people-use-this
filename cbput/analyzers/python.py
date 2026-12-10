"""Parse Python source without executing it."""

import ast
import tokenize
from pathlib import Path

from cbput.models import Finding
from cbput.analyzers.context import apply_context
from cbput.rules.gradio import analyze_gradio


def parse_source(path: Path) -> ast.Module:
    with tokenize.open(path) as source:
        return ast.parse(
            source.read(),
            filename=str(path),
        )


def analyze_python(
    tree: ast.Module,
    path: Path,
    imported_bindings=None,
) -> list[Finding]:
    return apply_context(
        tree,
        analyze_gradio(tree, path, imported_bindings),
        imported_bindings,
    )
