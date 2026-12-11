"""Source clues linking HTML click forwarding to a Gradio event control."""

import ast
from dataclasses import dataclass
from html.parser import HTMLParser
import re


@dataclass(frozen=True)
class ProxyRelationship:
    kind: str
    line: int
    expression: str
    target: str
    certainty: str
    markup_note: str = ""


# A deliberately narrow recognizer for a single click forwarded by ID.
_FORWARD = re.compile(
    r"""\s*document\.(querySelector|getElementById)\(\s*(['"])([^'"]+)\2\s*\)\.click\(\s*\)\s*;?\s*"""
)
_HOLE = re.compile(r"__cbput_slot_(\d+)__")
_ID = re.compile(r"[A-Za-z0-9_-]+")


class _ClickMarkup(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.handlers = []

    def handle_starttag(self, tag, attrs):
        handlers = [value for name, value in attrs if name == "onclick"]
        if len(handlers) == 1 and handlers[0]:
            names = {name for name, _ in attrs}
            note = ""
            if tag in {"div", "span"} and names.isdisjoint({"role", "tabindex", "contenteditable"}):
                note = "Forwarding markup has no native button semantics or explicit keyboard focus."
            self.handlers.append((self.getpos()[0], tag, handlers[0], note))


def _template(node, bindings, *, resolve_names=False):
    if resolve_names and isinstance(node, ast.Name):
        node = bindings.value(node)
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        if _HOLE.search(node.value):
            return None, ()
        return node.value, ()
    if not isinstance(node, ast.JoinedStr):
        return None, ()
    parts, slots = [], []
    for part in node.values:
        if isinstance(part, ast.Constant) and isinstance(part.value, str) and not _HOLE.search(part.value):
            parts.append(part.value)
        elif isinstance(part, ast.FormattedValue) and part.conversion == -1 and part.format_spec is None:
            parts.append(f"__cbput_slot_{len(slots)}__")
            slots.append(part.value)
        else:
            return None, ()
    return "".join(parts), tuple(slots)


def _selector_pattern(selector, slots, bindings):
    marker = _HOLE.fullmatch(selector)
    if marker is None:
        embedded = list(_HOLE.finditer(selector))
        if not embedded:
            return re.escape(selector), False, selector
        if len(embedded) != 1:
            return None, False, selector
        slot, = embedded
        index = int(slot[1]) if len(slot[1]) < 8 else len(slots)
        if index >= len(slots) or not isinstance(slots[index], ast.Name):
            return None, False, selector
        prefix, suffix = selector[:slot.start()], selector[slot.end():]
        if not prefix or not suffix:
            return None, False, selector
        pattern = re.escape(prefix) + r"[A-Za-z0-9_-]+" + re.escape(suffix)
        return pattern, True, ast.unparse(slots[index])
    index = int(marker[1]) if len(marker[1]) < 8 else len(slots)
    if index >= len(slots):
        return None, False, ""
    value, fields = _template(slots[index], bindings, resolve_names=True)
    if value is None:
        return None, False, ""
    expression = ast.unparse(slots[index])
    if not fields:
        return re.escape(value), False, value
    if len(fields) != 1 or not isinstance(fields[0], ast.Name):
        return None, False, expression
    prefix, suffix = value.split("__cbput_slot_0__", 1)
    if not prefix or not suffix:
        return None, False, expression
    return re.escape(prefix) + r"[A-Za-z0-9_-]+" + re.escape(suffix), True, expression


def click_forwarding(tree, bindings, element_id):
    """Report matching literal or templated handlers as source candidates."""
    if not _ID.fullmatch(element_id):
        return ()
    results = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Constant, ast.JoinedStr)):
            continue
        value, slots = _template(node, bindings)
        if not value or "onclick" not in value.lower() or "<" not in value or len(value) > 65536:
            continue
        markup = _ClickMarkup()
        try:
            markup.feed(value)
            markup.close()
        except (ValueError, AssertionError):
            continue
        for line, tag, handler, note in markup.handlers:
            match = _FORWARD.fullmatch(handler)
            if match is None:
                continue
            method, _, selector = match.groups()
            pattern, dynamic, expression = _selector_pattern(selector, slots, bindings)
            wanted = ("#" if method == "querySelector" else "") + element_id
            if pattern is not None and re.fullmatch(pattern, wanted):
                certainty = "conditional template match" if dynamic else "literal source match"
                results.append(ProxyRelationship(
                    "click forwarding", node.lineno + line - 1,
                    f"{tag} onclick via {method}({expression})", element_id, certainty, note,
                ))
    return tuple(dict.fromkeys(results))


def duplicate_element_id(tree, element_id):
    """Find repeated literal element IDs without assuming they coexist at runtime."""
    return sum(
        isinstance(node, ast.keyword)
        and node.arg == "elem_id"
        and isinstance(node.value, ast.Constant)
        and node.value.value == element_id
        for node in ast.walk(tree)
    ) > 1
