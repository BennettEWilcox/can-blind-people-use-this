"""Native HTML source evidence extraction contracts."""

import tempfile
import unittest
from pathlib import Path

from cbput.analyzers.html_source import (
    parse_html_bytes,
    parse_html_source,
)


class HTMLSourceTests(unittest.TestCase):

    def parse(self, source):
        return parse_html_bytes(
            source.encode("utf-8")
        )

    def test_native_elements(self):
        doc = self.parse(
            '<button>Play</button>'
            '<a href="/">Home</a>'
            '<input type="text">'
        )

        self.assertEqual(
            [e.tag for e in doc.elements],
            ["button", "a", "input"],
        )

    def test_case_normalization(self):
        doc = self.parse(
            '<BUTTON ARIA-LABEL="Play"></BUTTON>'
        )

        element = doc.elements[0]

        self.assertEqual(element.tag, "button")
        self.assertEqual(
            element.values("aria-label"),
            ("Play",),
        )

    def test_duplicate_attributes_preserved(self):
        doc = self.parse(
            '<button aria-label="Play" '
            'aria-label="Pause"></button>'
        )

        self.assertEqual(
            doc.elements[0].values("aria-label"),
            ("Play", "Pause"),
        )

    def test_boolean_attribute(self):
        doc = self.parse('<input disabled>')

        self.assertEqual(
            doc.elements[0].values("disabled"),
            ("",),
        )

        self.assertEqual(
            doc.elements[0].values("missing"),
            (),
        )

    def test_empty_and_unquoted_attributes(self):
        doc = self.parse(
            '<input id=email value="">'
        )

        element = doc.elements[0]

        self.assertEqual(
            element.values("id"), ("email",)
        )

        self.assertEqual(
            element.values("value"), ("",)
        )

    def test_raw_entity_attribute_preserved(self):
        doc = self.parse(
            '<button aria-label="A &amp; B"></button>'
        )

        attribute = doc.elements[0].attributes[0]

        self.assertEqual(
            attribute.raw_value, "A &amp; B"
        )

        self.assertEqual(
            attribute.value, "A & B"
        )

    def test_duplicate_ids_preserved(self):
        doc = self.parse(
            '<span id="x">One</span>'
            '<span id="x">Two</span>'
        )

        self.assertEqual(len(doc.ids["x"]), 2)

    def test_id_resolution_is_document_local(self):
        first = self.parse(
            '<span id="name">Play</span>'
        )

        second = self.parse(
            '<button aria-labelledby="name"></button>'
        )

        self.assertIn("name", first.ids)
        self.assertNotIn("name", second.ids)

    def test_explicit_label_candidates(self):
        doc = self.parse(
            '<label for="x">One</label>'
            '<label for="x">Two</label>'
            '<input id="x">'
        )

        self.assertEqual(
            len(doc.labels_for["x"]), 2
        )

    def test_parent_relationships(self):
        doc = self.parse(
            '<label>Email<span>'
            '<input type="email">'
            '</span></label>'
        )

        label, span, control = doc.elements

        self.assertIsNone(label.parent)
        self.assertEqual(span.parent, label.index)
        self.assertEqual(control.parent, span.index)

        self.assertEqual(
            [e.tag for e in doc.ancestors(control)],
            ["span", "label"],
        )

    def test_source_intervals(self):
        source = '<button> A &amp; B </button>'
        doc = self.parse(source)
        element = doc.elements[0]

        self.assertEqual(
            doc.source[
                element.start_byte:element.end_byte
            ].decode("utf-8"),
            source,
        )

        self.assertEqual(
            doc.source[
                element.content_start:element.content_end
            ],
            b" A &amp; B ",
        )

    def test_utf8_byte_coordinates(self):
        doc = self.parse(
            '<p>再生</p><button></button>'
        )

        button = doc.elements[1]

        self.assertEqual(button.line, 1)

        self.assertEqual(
            button.column,
            len('<p>再生</p>'.encode("utf-8")) + 1,
        )

    def test_crlf_coordinates(self):
        doc = self.parse(
            '<p>Text</p>\r\n<button></button>'
        )

        button = doc.elements[1]

        self.assertEqual(button.line, 2)
        self.assertEqual(button.column, 1)

    def test_comment_and_script_isolation(self):
        doc = self.parse(
            '<!-- <button></button> -->'
            '<script>let x = "<button>";</script>'
            '<button>Play</button>'
        )

        self.assertEqual(
            sum(e.tag == "button" for e in doc.elements),
            1,
        )

    def test_malformed_source_rejected(self):
        with self.assertRaises(SyntaxError):
            self.parse('<button aria-label="Play')

    def test_invalid_utf8_rejected(self):
        with self.assertRaises(UnicodeError):
            parse_html_bytes(b"\xff")

    def test_mismatched_structure_preserved(self):
        doc = self.parse(
            '<button><span>Play</button>'
        )

        span = next(
            e for e in doc.elements if e.tag == "span"
        )

        self.assertFalse(span.explicitly_closed)

    def test_empty_document(self):
        doc = self.parse("")

        self.assertEqual(doc.elements, ())
        self.assertEqual(doc.ids, {})

    def test_file_read_preserves_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "index.html"
            source = b'<button>\r\nPlay\r\n</button>'

            path.write_bytes(source)

            doc = parse_html_source(path)

            self.assertEqual(doc.source, source)

    def test_depth_limit(self):
        source = (
            "<div>" * 300
            + "Text"
            + "</div>" * 300
        )

        with self.assertRaises(SyntaxError):
            self.parse(source)


if __name__ == "__main__":
    unittest.main()
