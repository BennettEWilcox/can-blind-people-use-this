"""Internal language capabilities and analyzer dispatch contracts."""

from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Callable

from cbput.analyzers.imports import ProjectImports
from cbput.analyzers.python import analyze_python, parse_source
from cbput.models import AnalyzerResult, Finding
from cbput.analyzers.html_source import parse_html_source
from cbput.analyzers.html_analyzer import analyze_html


@dataclass(frozen=True)
class AnalyzerSpec:
    """Three-stage source analysis contract."""

    parse: Callable[[Path], object]
    prepare: Callable[[Path, dict], object]
    analyze: Callable[[object, Path, object], list[Finding] | AnalyzerResult]
    rule_ids: tuple[str, ...]
    limitations: tuple[str, ...]


@dataclass(frozen=True)
class LanguageCapability:
    extensions: tuple[str, ...]
    analyzer: AnalyzerSpec | None = None
    case_sensitive: bool = False

    def eligible(self, path: Path) -> bool:
        suffix = path.suffix
        if not self.case_sensitive:
            suffix = suffix.lower()
        return (
            self.analyzer is not None
            and suffix in self.extensions
        )


def _prepare_python(root, trees):
    return ProjectImports(root, trees) if root.is_dir() else None


def _analyze_python(tree, path, context):
    bindings = (
        context.framework_bindings(path, tree)
        if context is not None
        else None
    )
    return analyze_python(tree, path, bindings)


PYTHON_ANALYZER = AnalyzerSpec(
    parse=parse_source,
    prepare=_prepare_python,
    analyze=_analyze_python,
    rule_ids=("CBPUT-GR001",),
    limitations=(
        "Available Python checks are limited to Gradio button "
        "labels and contextual remediation evidence.",
    ),
)


def _prepare_html(root, trees):
    # Naming associations remain document-local.
    return None


HTML_ANALYZER = AnalyzerSpec(
    parse=parse_html_source,
    prepare=_prepare_html,
    analyze=analyze_html,
    rule_ids=("CBPUT-HTML001", "CBPUT-HTML002", "CBPUT-HTML003"),
    limitations=(
        "HTML analysis is limited to supported native button, hyperlink, "
        "and form-control naming evidence.",
        "HTML source evidence is not a computed browser accessible name.",
        "Rendered CSS, dynamic state, custom widgets and unsupported naming "
        "semantics require further review.",
        "HTML confidence refers to supported source evidence, not runtime "
        "accessibility or WCAG conformance.",
        "Automatic HTML corrections are not available.",
    ),
)


DEFAULT_REGISTRY = MappingProxyType({
    "python": LanguageCapability(
        (".py",), PYTHON_ANALYZER, case_sensitive=True
    ),
    "html": LanguageCapability((".html", ".htm"), HTML_ANALYZER),
    "javascript": LanguageCapability((".js", ".mjs")),
    "jsx": LanguageCapability((".jsx",)),
    "typescript": LanguageCapability((".ts",)),
    "tsx": LanguageCapability((".tsx",)),
    "css": LanguageCapability((".css",)),
})


def recognize_language(path, registry=DEFAULT_REGISTRY):
    suffix = path.suffix.lower()

    for language, capability in registry.items():
        if suffix in capability.extensions:
            return language

    return "unknown"
