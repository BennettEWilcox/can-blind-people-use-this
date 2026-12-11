"""Generate a review-only markup edit for a verified literal click forward."""

import ast
from dataclasses import dataclass
from hashlib import sha256
from html import escape
import re

from cbput.analyzers.callback_behavior import investigate_control
from cbput.dialog_template import trace_shared_template
from cbput.remediation import SourceEdit
from cbput.source_edits import preview_edits


_LITERAL_ACTION = re.compile(
    r"""<div(?P<css> class="[A-Za-z0-9_ -]+")? """
    r"""onclick="document\.(?:querySelector\('#(?P<selector>[A-Za-z0-9_-]+)'\)|"""
    r"""getElementById\('(?P<element>[A-Za-z0-9_-]+)'\))\.click\(\)">"""
    r"""(?P<glyph>[^<>&"'{}\w\s\\]{1,8})</div>"""
)


@dataclass(frozen=True)
class VerifiedDialogForward:
    """Independent observations about one original rendered action."""

    source_sha256: str
    target: str
    source_line: int
    matching_actions: int
    matching_targets: int
    observed_events: int
    intended_outcome_verified: bool
    template_context: str | None = None


@dataclass(frozen=True)
class DialogMarkupReview:
    """A generated edit for review, outside the automatic application API."""

    edit: SourceEdit | None
    reason: str


def propose_dialog_button(source, finding, evidence, *, approved_name, imported_bindings=None):
    """Offer a native-button markup preview when source and behavior agree."""

    def withheld(reason):
        return DialogMarkupReview(None, reason)

    fingerprint = sha256(source).hexdigest()
    if fingerprint != evidence.source_sha256:
        return withheld("Runtime evidence is bound to different source bytes.")
    if ((evidence.matching_actions, evidence.matching_targets, evidence.observed_events) != (1, 1, 1)
            or not evidence.intended_outcome_verified):
        return withheld("A unique forwarding relationship and intended outcome must be independently verified.")
    if not approved_name or not approved_name.strip() or not approved_name.isprintable() or any(
        character in approved_name for character in "{}\\"
    ):
        return withheld("An explicitly approved literal action name is required.")
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, UnicodeError):
        return withheld("Source cannot be parsed.")
    behavior = investigate_control(tree, finding, imported_bindings)
    if behavior is None or finding.remediation_status != "unresolved" or behavior.context.naming_evidence:
        return withheld("A unique unresolved source control must be reproduced.")
    links = [link for link in behavior.proxy_relationships if link.kind == "click forwarding"]
    if len(links) != 1:
        return withheld("Source forwarding is ambiguous.")
    link = links[0]
    if (link.target, link.line) != (evidence.target, evidence.source_line) or any(
        "Multiple source declarations" in note for note in behavior.proxy_indicators
    ):
        return withheld("Verified forwarding does not uniquely match the source.")
    if link.certainty == "conditional template match":
        return _propose_specialized_button(source, finding, tree, behavior, evidence, approved_name, fingerprint)
    if link.certainty != "literal source match" or evidence.template_context is not None:
        return withheld("Verified forwarding does not uniquely match the source.")
    if any(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
           and node.lineno <= link.line <= node.end_lineno for node in ast.walk(tree)):
        return withheld("Literal markup inside a function requires a verified template context.")
    lines = source.splitlines(keepends=True)
    try:
        line = lines[link.line - 1].decode("utf-8")
    except (UnicodeError, IndexError):
        return withheld("Forwarding source line cannot be decoded.")
    matches = [match for match in _LITERAL_ACTION.finditer(line)
               if (match["selector"] or match["element"]) == link.target]
    if len(matches) != 1:
        return withheld("Markup falls outside the supported literal glyph button shape.")
    match, = matches
    original = match.group().encode("utf-8")
    if source.count(original) != 1:
        return withheld("The literal forwarding markup occurs more than once.")
    start = sum(map(len, lines[:link.line - 1])) + len(line[:match.start()].encode("utf-8"))
    replacement = _native_button(match, approved_name).encode("utf-8")
    edit = SourceEdit(finding.file, start, start + len(original), original, replacement, fingerprint)
    try:
        ast.parse(preview_edits(source, (edit,), file=finding.file))
    except (SyntaxError, ValueError, UnicodeError):
        return withheld("The generated edit does not preserve parseable Python source.")
    return DialogMarkupReview(edit, "Review CSS, proxy exposure, keyboard behavior, focus, and callback effects before application.")


def _native_button(match, name):
    label = escape(name.strip(), quote=True)
    return (match.group().replace("<div", f'<button type="button" aria-label="{label}"', 1)
            .replace(f">{match['glyph']}</div>", f'<span aria-hidden="true">{match["glyph"]}</span></button>', 1))


def _propose_specialized_button(source, finding, tree, behavior, evidence, name, fingerprint):
    def withheld(reason):
        return DialogMarkupReview(None, reason)

    trace = trace_shared_template(tree, evidence.source_line)
    if trace is None or evidence.template_context is None:
        return withheld("Shared template callers or the verified context could not be resolved.")
    callbacks = [item for item in behavior.callbacks if item.event == "click"]
    if len(callbacks) != 1 or callbacks[0].definition_line is None:
        return withheld("The selected context has no unique source-backed click callback.")
    instances = [item for item in trace.instances if item.value == evidence.template_context]
    if len(instances) != 1 or not instances[0].uses_fallback:
        return withheld("The verified context does not identify one template caller.")
    markup = instances[0].markup
    matches = [match for match in _LITERAL_ACTION.finditer(markup)
               if (match["selector"] or match["element"]) == evidence.target]
    if len(matches) != 1 or any(
        evidence.target in instance.markup for instance in trace.instances if instance is not instances[0]
    ):
        return withheld("The selected context does not uniquely own the verified forwarding target.")
    match, = matches
    updated = markup[:match.start()] + _native_button(match, name) + markup[match.end():]
    lines = source.splitlines(keepends=True)
    return_line = lines[trace.return_line - 1]
    indent = return_line[:len(return_line) - len(return_line.lstrip(b" \t"))]
    if not indent or b"\t" in indent or b"\r" in return_line:
        return withheld("The template return indentation is unsupported.")
    guard = (f"if {trace.parameter} == {evidence.template_context!r}:\n"
             f"    return {updated!r}\n").encode("utf-8")
    replacement = b"".join(indent + line for line in guard.splitlines(keepends=True))
    offset = sum(map(len, lines[:trace.return_line - 1]))
    edit = SourceEdit(finding.file, offset, offset, b"", replacement, fingerprint)
    try:
        ast.parse(preview_edits(source, (edit,), file=finding.file))
    except (SyntaxError, ValueError, UnicodeError):
        return withheld("The generated context guard does not preserve parseable Python source.")
    return DialogMarkupReview(edit, "Review the selected instance and all unchanged template contexts independently before application.")
