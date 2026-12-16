import unittest

from cbput.analyzers.html_source import parse_html_bytes
from cbput.analyzers.html_naming import evaluate_document


class HTMLVoidBoundaryTests(unittest.TestCase):
    def document(self, source):
        return parse_html_bytes(source.encode("utf-8"))

    def check_name(self, source, expected):
        result = evaluate_document(self.document(source))
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].evidence.state, "present")
        self.assertEqual(result[0].evidence.name, expected)

    def test_void_source_intervals(self):
        for opening in (
            '<input type="radio">',
            '<img alt="Play">',
            '<br>',
        ):
            with self.subTest(opening=opening):
                source = f"<div>{opening}Trailing text</div>"
                document = self.document(source)
                element = document.elements[1]

                expected = len(
                    ("<div>" + opening).encode("utf-8")
                )

                self.assertEqual(element.end_byte, expected)
                self.assertEqual(element.content_start, expected)
                self.assertEqual(element.content_end, expected)
                self.assertEqual(element.parent, 0)

    def test_implicit_trailing_labels(self):
        cases = [
            (
                '<label><input type="radio">Yes</label>',
                "Yes",
            ),
            (
                '<label><input type="checkbox">Remember me</label>',
                "Remember me",
            ),
            (
                '<label><input type="email">Email</label>',
                "Email",
            ),
        ]

        for source, name in cases:
            with self.subTest(source=source):
                self.check_name(source, name)

    def test_label_text_and_entities_on_both_sides(self):
        self.check_name(
            '<label>Before <input type="radio"> after</label>',
            "Before after",
        )

        self.check_name(
            '<label><input type="radio">再生 &amp; 停止</label>',
            "再生 & 停止",
        )

    def test_void_descendants_preserve_following_text(self):
        for source, name in [
            (
                '<button><img alt="Play"> audio</button>',
                "Play audio",
            ),
            (
                '<button>Line<br>Break</button>',
                "Line Break",
            ),
            (
                '<button><img alt="" aria-hidden="true">Play</button>',
                "Play",
            ),
        ]:
            with self.subTest(source=source):
                self.check_name(source, name)

    def test_nonvoid_sibling_structure_preserved(self):
        source = (
            '<label><input type="email">'
            '<span>Email</span></label>'
        )

        document = self.document(source)

        self.assertEqual(
            [element.tag for element in document.elements],
            ["label", "input", "span"],
        )

        self.assertEqual(document.elements[1].parent, 0)
        self.assertEqual(document.elements[2].parent, 0)

        self.check_name(source, "Email")
