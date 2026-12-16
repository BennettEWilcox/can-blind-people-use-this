"""Conservative HTML naming evidence, not computed browser names."""

from dataclasses import dataclass
from html import unescape
from html.entities import html5
import re

from cbput.analyzers.html_source import HTMLDocument, HTMLElement


BUTTON_RULE = "CBPUT-HTML001"
LINK_RULE = "CBPUT-HTML002"
FORM_RULE = "CBPUT-HTML003"

INPUT_TYPES = frozenset({
    "text", "email", "password", "search", "tel",
    "checkbox", "radio", "submit", "reset", "button", "image",
})

LABELABLE = frozenset({
    "button", "input", "select", "textarea",
    "meter", "output", "progress",
})

MAX_TEXT_BYTES = 65536
MAX_VISITS = 2048
MAX_DEPTH = 64

SPACE = re.compile(r"[ \t\r\n\f]+")
ENTITY = re.compile(
    r"&(?:#[0-9]+|#[xX][0-9a-fA-F]+|[A-Za-z][A-Za-z0-9]*);"
)


@dataclass(frozen=True)
class NamingEvidence:
    state: str
    name: str | None
    reason: str


@dataclass(frozen=True)
class NamingAssessment:
    element: HTMLElement
    rule_id: str
    evidence: NamingEvidence


class UncertainNaming(Exception):
    """Source evidence is insufficient for a supported conclusion."""


def normalize(text):
    return SPACE.sub(" ", text).strip(" \t\r\n\f")


def has_text(text):
    return bool(text and text.strip())


def decode_source_text(raw):
    if len(raw) > MAX_TEXT_BYTES:
        raise UncertainNaming("Naming text exceeds analysis limit.")

    if any(marker in raw for marker in ("{{", "{%", "${", "<%", "\0")):
        raise UncertainNaming("Potential dynamic or invalid naming text.")

    parts = []
    position = 0

    while position < len(raw):
        amp = raw.find("&", position)

        if amp < 0:
            parts.append(raw[position:])
            break

        parts.append(raw[position:amp])
        match = ENTITY.match(raw, amp)

        if match:
            token = match.group()

            if not token.startswith("&#") and token[1:] not in html5:
                raise UncertainNaming("Unrecognized character reference.")

            try:
                decoded = unescape(token)
            except (ValueError, OverflowError) as error:
                raise UncertainNaming(
                    "Invalid character reference."
                ) from error

            if not decoded:
                raise UncertainNaming("Ambiguous character reference.")

            parts.append(decoded)
            position = match.end()
        else:
            following = raw[amp + 1:amp + 2]

            if following and (
                following == "#"
                or following.isascii() and following.isalnum()
            ):
                raise UncertainNaming(
                    "Ambiguous or unterminated character reference."
                )

            parts.append("&")
            position = amp + 1

    return "".join(parts)


def attribute(element, name):
    matches = tuple(
        item for item in element.attributes if item.name == name
    )

    if len(matches) > 1:
        raise UncertainNaming(f"Duplicate {name} attributes.")

    if not matches:
        return None

    return decode_source_text(matches[0].raw_value)


def input_type(element):
    value = attribute(element, "type")
    return (value or "text").lower()


def classify_target(element):
    if element.tag == "button":
        return BUTTON_RULE

    if element.tag == "a" and element.values("href"):
        return LINK_RULE

    if element.tag in {"select", "textarea"}:
        return FORM_RULE

    if element.tag == "input":
        try:
            kind = input_type(element)
        except UncertainNaming:
            return FORM_RULE

        if kind in INPUT_TYPES:
            return FORM_RULE

    return None


def present(name, reason):
    return NamingEvidence("present", name, reason)


class NamingAnalyzer:
    def __init__(self, document: HTMLDocument):
        self.document = document
        self.children = {}

        for element in document.elements:
            self.children.setdefault(element.parent, []).append(element)

        self.ids_uncertain = False
        self.labels_uncertain = False

        for element in document.elements:
            try:
                attribute(element, "id")
            except UncertainNaming:
                self.ids_uncertain = True

            if element.tag == "label":
                try:
                    attribute(element, "for")
                except UncertainNaming:
                    self.labels_uncertain = True

    def visit(self, depth):
        self.remaining -= 1

        if self.remaining < 0 or depth > MAX_DEPTH:
            raise UncertainNaming("Naming traversal exceeds analysis limit.")

    def guard(self, element, *, role=True):
        for name in ("class", "style"):
            if has_text(attribute(element, name)):
                raise UncertainNaming(
                    f"{name} may affect rendered naming evidence."
                )

        if role and has_text(attribute(element, "role")):
            raise UncertainNaming("Explicit role requires semantic review.")

        if element.values("inert"):
            raise UncertainNaming("Inert content requires semantic review.")

        if element.values("contenteditable"):
            raise UncertainNaming("Editable content requires semantic review.")

        if not element.explicitly_closed:
            raise UncertainNaming("Uncertain element closure.")

    def hidden(self, element):
        native = attribute(element, "hidden")
        aria = attribute(element, "aria-hidden")

        if aria is not None and aria.lower() not in {"true", "false"}:
            raise UncertainNaming("Ambiguous aria-hidden attribute.")

        return native is not None or (
            aria is not None and aria.lower() == "true"
        )

    def context(self, element):
        ancestors = tuple(self.document.ancestors(element))
        chain = (element, *ancestors)

        if any(item.tag == "template" for item in chain):
            return False

        if any(item.tag in {"svg", "math", "noscript"} for item in chain):
            raise UncertainNaming("Unsupported element context.")

        for item in chain:
            for name in ("class", "style"):
                if has_text(attribute(item, name)):
                    raise UncertainNaming(
                        f"Element or ancestor {name} requires rendered review."
                    )

            if item.values("inert") or item.values("contenteditable"):
                raise UncertainNaming("Interaction context requires review.")

            if self.hidden(item):
                return False

        for item in ancestors:
            if item.tag == "button" or (
                item.tag == "a" and item.values("href")
            ):
                raise UncertainNaming("Nested interactive element.")

        return True

    def descendants(self, element):
        stack = [
            (child, 1)
            for child in reversed(self.children.get(element.index, ()))
        ]

        while stack:
            child, depth = stack.pop()
            self.visit(depth)
            yield child

            stack.extend(
                (item, depth + 1)
                for item in reversed(self.children.get(child.index, ()))
            )

    def structure(self, element):
        if element.tag not in {"button", "a"}:
            return

        for child in self.descendants(element):
            if child.tag in LABELABLE or (
                child.tag == "a" and child.values("href")
            ):
                raise UncertainNaming("Nested interactive element.")

            if child.tag in {"summary", "iframe"}:
                raise UncertainNaming("Nested interactive content.")

            if child.values("tabindex") or child.values("contenteditable"):
                raise UncertainNaming("Nested focusable or editable content.")

    def gap(self, start, end):
        if start > end:
            raise UncertainNaming("Inconsistent source intervals.")

        raw = self.document.source[start:end]

        if len(raw) > MAX_TEXT_BYTES:
            raise UncertainNaming("Source text exceeds analysis limit.")

        if b"<" in raw:
            raise UncertainNaming("Unsupported markup in text interval.")

        return decode_source_text(raw.decode("utf-8"))

    def text(self, element, *, skip=None, include_hidden=False, depth=0):
        self.visit(depth)
        self.guard(element)

        if element.index == skip:
            return ""

        if self.hidden(element) and not include_hidden:
            return ""

        if element.content_end - element.content_start > MAX_TEXT_BYTES:
            raise UncertainNaming("Naming subtree exceeds analysis limit.")

        parts = []
        cursor = element.content_start

        for child in self.children.get(element.index, ()):
            self.visit(depth + 1)

            if not (
                cursor <= child.start_byte <= child.end_byte
                <= element.content_end
            ):
                raise UncertainNaming("Inconsistent child source intervals.")

            parts.append(self.gap(cursor, child.start_byte))
            cursor = child.end_byte

            if child.index == skip:
                continue

            self.guard(child)

            if self.hidden(child) and not include_hidden:
                continue

            if child.values("aria-label") or child.values("aria-labelledby"):
                raise UncertainNaming("Descendant naming requires review.")

            if child.tag == "span":
                parts.append(self.text(
                    child,
                    skip=skip,
                    include_hidden=include_hidden,
                    depth=depth + 1,
                ))
            elif child.tag == "img":
                alt = attribute(child, "alt")

                if alt is None:
                    raise UncertainNaming("Image alternative is unspecified.")

                if has_text(alt):
                    parts.append(" " + alt + " ")
            elif child.tag == "br":
                parts.append(" ")
            else:
                raise UncertainNaming(
                    f"Unsupported naming descendant: {child.tag}."
                )

        parts.append(self.gap(cursor, element.content_end))
        return "".join(parts)

    def referenced_name(self, reference, target):
        if self.ids_uncertain:
            raise UncertainNaming("Document ID evidence is ambiguous.")

        identifiers = SPACE.split(normalize(reference))

        if len(set(identifiers)) != len(identifiers):
            raise UncertainNaming("Repeated naming reference.")

        names = []

        for identifier in identifiers:
            matches = self.document.ids.get(identifier, ())

            if len(matches) != 1:
                raise UncertainNaming(
                    "Unresolved or ambiguous aria-labelledby reference."
                )

            element = self.document.elements[matches[0]]

            if element.index == target.index:
                raise UncertainNaming("Self-referential naming.")

            self.guard(element)

            if element.values("aria-labelledby"):
                raise UncertainNaming("Chained naming reference requires review.")

            if element.tag not in {"span", "div", "p", "label"}:
                raise UncertainNaming("Unsupported naming reference element.")

            for ancestor in self.document.ancestors(element):
                if ancestor.tag in {"template", "svg", "math", "noscript"}:
                    raise UncertainNaming("Unsupported reference context.")

                if (
                    self.hidden(ancestor)
                    or ancestor.values("style")
                    or ancestor.values("class")
                ):
                    raise UncertainNaming("Referenced ancestor requires review.")

            label = attribute(element, "aria-label")

            if has_text(label):
                names.append(label)
            else:
                names.append(self.text(
                    element,
                    include_hidden=self.hidden(element),
                ))

        value = normalize(" ".join(names))

        if not has_text(value):
            raise UncertainNaming("Referenced naming evidence is empty.")

        return present(value, "Document-local aria-labelledby evidence.")

    def native_labels(self, element):
        if element.tag not in LABELABLE:
            return None

        if self.labels_uncertain:
            raise UncertainNaming("Document label association is ambiguous.")

        identifier = attribute(element, "id")
        candidates = {}

        if identifier:
            if self.ids_uncertain:
                raise UncertainNaming("Document ID evidence is ambiguous.")

            if len(self.document.ids.get(identifier, ())) != 1:
                raise UncertainNaming("Ambiguous native label target ID.")

            for index in self.document.labels_for.get(identifier, ()):
                label = self.document.elements[index]
                candidates[index] = label

        for ancestor in self.document.ancestors(element):
            if ancestor.tag != "label":
                continue

            explicit = attribute(ancestor, "for")

            if explicit is not None and (
                not identifier or explicit != identifier
            ):
                raise UncertainNaming("Conflicting enclosing label association.")

            candidates[ancestor.index] = ancestor

        names = []

        for index in sorted(candidates):
            label = candidates[index]

            if not self.context(label):
                raise UncertainNaming("Hidden native label requires review.")

            if label.values("aria-label") or label.values("aria-labelledby"):
                raise UncertainNaming("Native label naming requires review.")

            for child in self.descendants(label):
                if child.index == element.index:
                    continue

                if child.tag == "input" and input_type(child) == "hidden":
                    continue

                if child.tag in LABELABLE or child.tag == "label":
                    raise UncertainNaming("Ambiguous labelable descendants.")

            names.append(self.text(label, skip=element.index))

        value = normalize(" ".join(names))

        if has_text(value):
            return present(value, "Native label association evidence.")

        return None

    def evaluate(self, element):
        self.remaining = MAX_VISITS

        try:
            if not self.context(element):
                return None

            self.guard(element)
            self.structure(element)

            if element.tag == "a":
                attribute(element, "href")

            if element.tag == "input":
                kind = input_type(element)
            else:
                kind = None

            reference = attribute(element, "aria-labelledby")

            if has_text(reference):
                return self.referenced_name(reference, element)

            label = attribute(element, "aria-label")

            if has_text(label):
                return present(
                    normalize(label), "Explicit aria-label evidence."
                )

            native = self.native_labels(element)

            if native is not None:
                return native

            if element.tag in {"button", "a"}:
                content = normalize(self.text(element))

                if has_text(content):
                    return present(content, "Supported source content evidence.")

            if kind in {"submit", "reset", "button"}:
                value = attribute(element, "value")

                if has_text(value):
                    return present(
                        normalize(value), "Native input value evidence."
                    )

                if value is None and kind in {"submit", "reset"}:
                    return present(
                        None, "Native default button naming mechanism."
                    )

                if value is not None and kind in {"submit", "reset"}:
                    raise UncertainNaming(
                        "Explicit empty native button value requires review."
                    )

            if kind == "image":
                alt = attribute(element, "alt")

                if has_text(alt):
                    return present(
                        normalize(alt), "Native image alternative evidence."
                    )

            title = attribute(element, "title")

            if has_text(title):
                return present(normalize(title), "Title fallback evidence.")

            if kind == "image":
                raise UncertainNaming(
                    "Image input fallback naming requires rendered review."
                )

            if element.tag in {"input", "textarea"} and has_text(
                attribute(element, "placeholder")
            ):
                raise UncertainNaming(
                    "Placeholder fallback naming requires rendered review."
                )

            return NamingEvidence(
                "absent", None,
                "No supported naming evidence detected in static source.",
            )

        except UncertainNaming as error:
            return NamingEvidence("indeterminate", None, str(error))


def evaluate_document(document):
    analyzer = NamingAnalyzer(document)
    results = []

    for element in document.elements:
        rule = classify_target(element)

        if rule is None:
            continue

        evidence = analyzer.evaluate(element)

        if evidence is not None:
            results.append(NamingAssessment(element, rule, evidence))

    return tuple(results)
