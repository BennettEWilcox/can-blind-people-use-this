"""Bounded HTML source evidence, not browser DOM semantics."""

from dataclasses import dataclass
from html import unescape
from pathlib import Path
from types import MappingProxyType
from typing import Mapping

from tree_sitter import Language, Parser
import tree_sitter_html


MAX_ELEMENT_DEPTH = 256
MAX_ELEMENTS = 100_000

VOID_ELEMENTS = frozenset({
    "area", "base", "br", "col", "embed",
    "hr", "img", "input", "link", "meta",
    "param", "source", "track", "wbr",
})

ELEMENT_NODES = frozenset({
    "element", "script_element", "style_element",
})


@dataclass(frozen=True)
class HTMLAttribute:
    name: str
    raw_value: str
    value: str
    start_byte: int
    end_byte: int


@dataclass(frozen=True)
class HTMLElement:
    index: int
    tag: str
    attributes: tuple[HTMLAttribute, ...]
    parent: int | None
    start_byte: int
    end_byte: int
    content_start: int
    content_end: int
    line: int
    column: int
    explicitly_closed: bool

    def values(self, name: str) -> tuple[str, ...]:
        return tuple(
            attribute.value
            for attribute in self.attributes
            if attribute.name == name.lower()
        )


@dataclass(frozen=True)
class HTMLDocument:
    source: bytes
    elements: tuple[HTMLElement, ...]
    ids: Mapping[str, tuple[int, ...]]
    labels_for: Mapping[str, tuple[int, ...]]

    def ancestors(self, element: HTMLElement):
        parent = element.parent

        while parent is not None:
            ancestor = self.elements[parent]
            yield ancestor
            parent = ancestor.parent


def _text(source, node):
    return source[
        node.start_byte:node.end_byte
    ].decode("utf-8")


def _child(node, types):
    return next(
        (
            child for child in node.named_children
            if child.type in types
        ),
        None,
    )


def _attributes(source, start_tag):
    attributes = []

    for node in start_tag.named_children:
        if node.type != "attribute":
            continue

        name = _child(node, {"attribute_name"})

        if name is None:
            raise SyntaxError(
                "HTML attribute name unavailable."
            )

        value = _child(
            node,
            {"attribute_value", "quoted_attribute_value"},
        )

        raw = ""

        if value is not None:
            raw = _text(source, value)

            if value.type == "quoted_attribute_value":
                if (
                    len(raw) < 2
                    or raw[0] not in ("'", '"')
                    or raw[-1] != raw[0]
                ):
                    raise SyntaxError(
                        "HTML attribute quoting ambiguous."
                    )

                raw = raw[1:-1]

        attributes.append(
            HTMLAttribute(
                name=_text(source, name).lower(),
                raw_value=raw,
                value=unescape(raw),
                start_byte=node.start_byte,
                end_byte=node.end_byte,
            )
        )

    return tuple(attributes)


def parse_html_bytes(source: bytes) -> HTMLDocument:
    # Reject invalid UTF-8 rather than silently replacing bytes.
    source.decode("utf-8")

    parser = Parser(
        Language(tree_sitter_html.language())
    )

    root = parser.parse(source).root_node

    if root.has_error:
        raise SyntaxError(
            "HTML source contains parser errors."
        )

    elements = []
    ids = {}
    labels = {}

    # Iterative traversal avoids Python recursion limits.
    stack = [(root, None, 0)]

    while stack:
        node, parent, depth = stack.pop()

        if node.type in ELEMENT_NODES:
            depth += 1

            if depth > MAX_ELEMENT_DEPTH:
                raise SyntaxError(
                    "HTML element depth limit exceeded."
                )

            if len(elements) >= MAX_ELEMENTS:
                raise SyntaxError(
                    "HTML element count limit exceeded."
                )

            start = _child(
                node,
                {"start_tag", "self_closing_tag"},
            )

            if start is None:
                raise SyntaxError(
                    "HTML start tag unavailable."
                )

            tag_node = _child(start, {"tag_name"})

            if tag_node is None:
                raise SyntaxError(
                    "HTML tag name unavailable."
                )

            tag = _text(source, tag_node).lower()

            end = _child(node, {"end_tag"})

            matching_end = False

            if end is not None:
                end_name = _child(end, {"tag_name"})

                matching_end = (
                    end_name is not None
                    and _text(
                        source, end_name
                    ).lower() == tag
                )

            # HTML void elements have no content. The grammar may
            # include following text in their parser-node intervals.
            # Retain only the opening-tag interval for those elements.
            is_void = tag in VOID_ELEMENTS

            if is_void and end is not None:
                raise SyntaxError(
                    "Unexpected closing tag for HTML void element."
                )

            element = HTMLElement(
                index=len(elements),
                tag=tag,
                attributes=_attributes(source, start),
                parent=parent,
                start_byte=node.start_byte,
                end_byte=(
                    start.end_byte if is_void else node.end_byte
                ),
                content_start=start.end_byte,
                content_end=(
                    start.end_byte
                    if is_void
                    else (
                        end.start_byte
                        if end is not None
                        else node.end_byte
                    )
                ),
                line=node.start_point.row + 1,
                column=node.start_point.column + 1,
                explicitly_closed=(
                    tag in VOID_ELEMENTS
                    or matching_end
                ),
            )

            elements.append(element)

            for identifier in set(element.values("id")):
                if identifier:
                    ids.setdefault(
                        identifier, []
                    ).append(element.index)

            if tag == "label":
                for target in set(element.values("for")):
                    if target:
                        labels.setdefault(
                            target, []
                        ).append(element.index)

            # Void elements cannot become structural parents.
            # Preserve subsequent source content within the existing
            # enclosing element instead of absorbing it into the void tag.
            if is_void:
                depth -= 1
            else:
                parent = element.index

        for child in reversed(node.named_children):
            stack.append((child, parent, depth))

    return HTMLDocument(
        source=source,
        elements=tuple(elements),
        ids=MappingProxyType({
            key: tuple(value)
            for key, value in sorted(ids.items())
        }),
        labels_for=MappingProxyType({
            key: tuple(value)
            for key, value in sorted(labels.items())
        }),
    )


def parse_html_source(path: Path) -> HTMLDocument:
    return parse_html_bytes(path.read_bytes())
