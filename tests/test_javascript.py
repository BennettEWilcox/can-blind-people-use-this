"""Tests for syntax-aware accessibility recognition."""

import unittest

from cbput.analyzers.javascript import (
    has_mapped_aria_assignment,
)


LOOKUP = """
const button = document.getElementById(id);
"""

ASSIGNMENT = """
button.setAttribute('aria-label', label);
"""


def mapped_script(body):
    return (
        "(data) => {"
        "for (const [id, label] of Object.entries(data)) {"
        + body +
        "}}"
    )


class JavaScriptTests(unittest.TestCase):

    def test_valid_mapping(self):
        self.assertTrue(
            has_mapped_aria_assignment(
                mapped_script(LOOKUP + ASSIGNMENT)
            )
        )

    def test_comment_only(self):
        self.assertFalse(
            has_mapped_aria_assignment(
                mapped_script(
                    LOOKUP + "/*" + ASSIGNMENT + "*/"
                )
            )
        )

    def test_string_only(self):
        self.assertFalse(
            has_mapped_aria_assignment(
                mapped_script(
                    LOOKUP +
                    'const example = "' +
                    ASSIGNMENT.strip() +
                    '";'
                )
            )
        )

    def test_wrong_attribute(self):
        self.assertFalse(
            has_mapped_aria_assignment(
                mapped_script(
                    LOOKUP +
                    ASSIGNMENT.replace(
                        "aria-label", "title"
                    )
                )
            )
        )

    def test_wrong_label_variable(self):
        self.assertFalse(
            has_mapped_aria_assignment(
                mapped_script(
                    LOOKUP +
                    ASSIGNMENT.replace(
                        ", label", ", unrelated"
                    )
                )
            )
        )

    def test_wrong_element_id(self):
        self.assertFalse(
            has_mapped_aria_assignment(
                mapped_script(
                    LOOKUP.replace(
                        "(id)", "(unrelated)"
                    ) + ASSIGNMENT
                )
            )
        )

    def test_missing_lookup(self):
        self.assertFalse(
            has_mapped_aria_assignment(
                mapped_script(ASSIGNMENT)
            )
        )

    def test_missing_assignment(self):
        self.assertFalse(
            has_mapped_aria_assignment(
                mapped_script(LOOKUP)
            )
        )

    def test_invalid_javascript(self):
        self.assertFalse(
            has_mapped_aria_assignment(
                "const = {"
            )
        )

    def test_separate_loops(self):
        self.assertFalse(
            has_mapped_aria_assignment(
                mapped_script(LOOKUP) + ";" +
                mapped_script(ASSIGNMENT)
            )
        )


if __name__ == "__main__":
    unittest.main()
