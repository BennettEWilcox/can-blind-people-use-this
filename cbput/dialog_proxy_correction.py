"""Generate a review-only markup edit for a verified literal click forward."""

import ast
from dataclasses import dataclass
from hashlib import sha256
from html import escape
from html.parser import HTMLParser
import re

from cbput.analyzers.callback_behavior import investigate_control
from cbput.analyzers.scope import ScopeIndex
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


@dataclass(frozen=True)
class DialogPairReview:
    """Coordinated edits for one independently verified action pair."""

    edits: tuple[SourceEdit, ...]
    reason: str


def propose_dialog_button_pair(source, selections, *, imported_bindings=None):
    """Review both immediate actions together, leaving dialog lifecycle unchanged."""

    def withheld(reason):
        return DialogPairReview((), reason)

    if len(selections) != 2:
        return withheld("A complete dialog action pair is required.")
    targets = {evidence.target for _, evidence, _ in selections}
    files = {finding.file for finding, _, _ in selections}
    names = {name.strip().casefold() for _, _, name in selections if isinstance(name, str)}
    if len(targets) != 2 or len(files) != 1 or len(names) != 2:
        return withheld("The actions must have distinct targets and names in one source file.")
    contexts = {evidence.template_context for _, evidence, _ in selections}
    if len(contexts) != 1:
        return withheld("Both actions must belong to the same template context.")
    context, = contexts

    edits = []
    for finding, evidence, name in selections:
        review = propose_dialog_button(source, finding, evidence, approved_name=name,
                                       imported_bindings=imported_bindings)
        if review.edit is None:
            return withheld(review.reason)
        edits.append(review.edit)
    if context is not None:
        return _propose_specialized_pair(source, selections, edits, context)

    first, second = sorted(edits, key=lambda edit: edit.start)

    # Require the two reviewed actions to be immediate siblings and the
    # only content in their container. Also bind them to one real literal,
    # so matching text in comments or separate renderers cannot pair.
    if not _complete_pair_container(source, (first.start, first.end), (second.start, second.end)):
        return withheld("The actions do not form a complete literal container.")
    tree = ast.parse(source)
    scope = ScopeIndex(tree, imported_bindings)
    lines = source.splitlines(keepends=True)
    literals = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "HTML" and isinstance(node.func.value, ast.Name)
                and scope.resolve(node.func.value.id, node) == "gradio_module"
                and all(keyword.arg is not None for keyword in node.keywords)):
            continue
        values = [*node.args, *(keyword.value for keyword in node.keywords if keyword.arg == "value")]
        if len(values) != 1 or not isinstance(values[0], ast.Constant) or not isinstance(values[0].value, str):
            continue
        literal, = values
        start = sum(map(len, lines[:literal.lineno - 1])) + literal.col_offset
        end = sum(map(len, lines[:literal.end_lineno - 1])) + literal.end_col_offset
        if start <= first.start and second.end <= end:
            literals.append((literal.value, start, end))
    if len(literals) != 1:
        return withheld("A common literal passed directly to Gradio HTML could not be verified.")
    (markup, start, end), = literals
    # Python decodes physical CRLF as LF inside literals. Compare in that
    # coordinate space only; the edits and their fingerprints use raw bytes.
    encoded = markup.encode("utf-8")
    segment = source[start:end].replace(b"\r\n", b"\n")
    offset = segment.find(encoded)
    first_offset = len(source[start:first.start].replace(b"\r\n", b"\n")) - offset
    second_offset = len(source[start:second.start].replace(b"\r\n", b"\n")) - offset
    if offset < 0 or segment.count(encoded) != 1 or not _active_html_actions(
        markup, first_offset, second_offset
    ):
        return withheld("Both actions must occur in active HTML content.")
    for finding, _, _ in selections:
        behavior = investigate_control(tree, finding, imported_bindings)
        callbacks = [item for item in behavior.callbacks if item.event == "click"]
        if len(callbacks) != 1 or callbacks[0].definition_line is None:
            return withheld("Each target requires a unique source-backed click callback.")
    return _verify_pair_preview(source, (first, second))


def _complete_pair_container(markup, first, second):
    return (first[1] <= second[0] and not markup[first[1]:second[0]].strip()
            and re.search(rb'<div(?: class="[A-Za-z0-9_ -]+")?>\s*$', markup[:first[0]])
            and re.match(rb'\s*</div>', markup[second[1]:]))


class _ActiveHTMLActions(HTMLParser):
    inactive = frozenset((
        "template", "textarea", "script", "style", "noscript", "title", "xmp",
        "iframe", "noembed", "noframes", "plaintext", "svg", "math", "select",
    ))
    void = frozenset("area base br col embed hr img input link meta param source track wbr".split())

    def __init__(self, markup):
        super().__init__()
        self.lines = markup.split("\n")
        self.line_offsets = [0]
        for line in self.lines[:-1]:
            self.line_offsets.append(self.line_offsets[-1] + len(line.encode("utf-8")) + 1)
        self.stack = []
        self.active_divs = set()
        self.balanced = True

    def handle_starttag(self, tag, attrs):
        if tag == "div" and self.inactive.isdisjoint(self.stack):
            line, column = self.getpos()
            self.active_divs.add(self.line_offsets[line - 1] + len(self.lines[line - 1][:column].encode("utf-8")))
        if tag not in self.void:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        # HTML does not honor a self-closing slash on ordinary elements.
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if not self.stack or self.stack[-1] != tag:
            self.balanced = False
        else:
            self.stack.pop()


def _active_html_actions(markup, *offsets):
    parser = _ActiveHTMLActions(markup)
    try:
        parser.feed(markup)
        parser.close()
    except AssertionError:
        return False
    return parser.balanced and not parser.stack and parser.active_divs.issuperset(offsets)


def _verify_pair_preview(source, edits):
    try:
        ast.parse(preview_edits(source, edits, file=edits[0].file))
    except (SyntaxError, ValueError, UnicodeError):
        return DialogPairReview((), "The combined markup does not preserve parseable Python source.")
    return DialogPairReview(
        edits,
        "Independently verify appearance, keyboard activation, focus, proxy exposure and both callback outcomes before application.",
    )


def _propose_specialized_pair(source, selections, edits, context):
    # Each individual proposal already establishes unique source and runtime
    # evidence. Join them only if their guards target the same renderer.
    tree = ast.parse(source)
    traces = [trace_shared_template(tree, evidence.source_line) for _, evidence, _ in selections]
    first_edit, second_edit = edits
    if traces[0] is None or traces[0] != traces[1] or first_edit.start != second_edit.start:
        return DialogPairReview((), "The actions do not share one verified template return.")
    trace = traces[0]
    instance, = (item for item in trace.instances if item.value == context)
    markup = instance.markup
    names = {evidence.target: name for _, evidence, name in selections}
    matches = [match for match in _LITERAL_ACTION.finditer(markup)
               if (match["selector"] or match["element"]) in names]
    if len(matches) != 2:
        return DialogPairReview((), "Both forwarding actions must occur once in the verified instance.")
    first, second = matches
    encoded = markup.encode("utf-8")

    def span(match):
        return tuple(len(markup[:index].encode("utf-8")) for index in match.span())

    if not (_complete_pair_container(encoded, span(first), span(second))
            and _active_html_actions(markup, span(first)[0], span(second)[0])):
        return DialogPairReview((), "The verified template actions do not form a complete literal container.")
    updated = markup
    for match in reversed(matches):
        name = names[match["selector"] or match["element"]]
        updated = updated[:match.start()] + _native_button(match, name) + updated[match.end():]
    edit = _template_guard_edit(source, first_edit.file, trace, context, updated, first_edit.source_sha256)
    if edit is None:
        return DialogPairReview((), "The template return indentation is unsupported.")
    return _verify_pair_preview(source, (edit,))


def _native_button(match, name):
    label = escape(name.strip(), quote=True)
    return (match.group().replace("<div", f'<button type="button" aria-label="{label}"', 1)
            .replace(f">{match['glyph']}</div>", f'><span aria-hidden="true">{match["glyph"]}</span></button>', 1))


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
    edit = _template_guard_edit(source, finding.file, trace, evidence.template_context, updated, fingerprint)
    if edit is None:
        return withheld("The template return indentation is unsupported.")
    try:
        ast.parse(preview_edits(source, (edit,), file=finding.file))
    except (SyntaxError, ValueError, UnicodeError):
        return withheld("The generated context guard does not preserve parseable Python source.")
    return DialogMarkupReview(edit, "Review the selected instance and all unchanged template contexts independently before application.")


def _template_guard_edit(source, file, trace, context, updated, fingerprint):
    lines = source.splitlines(keepends=True)
    return_line = lines[trace.return_line - 1]
    # Follow the return line's terminator, or its preceding line at EOF.
    neighbor = return_line
    if not neighbor.endswith(b"\n") and trace.return_line > 1:
        neighbor = lines[trace.return_line - 2]
    newline = b"\r\n" if neighbor.endswith(b"\r\n") else b"\n"
    indent = return_line[:len(return_line) - len(return_line.lstrip(b" \t"))]
    if not indent or b"\t" in indent or b"\r" in return_line.removesuffix(b"\r\n"):
        return None
    replacement = newline.join((
        indent + f"if {trace.parameter} == {context!r}:".encode("utf-8"),
        indent + f"    return {updated!r}".encode("utf-8"),
        b"",
    ))
    offset = sum(map(len, lines[:trace.return_line - 1]))
    return SourceEdit(file, offset, offset, b"", replacement, fingerprint)
