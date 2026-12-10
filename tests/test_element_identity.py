"""Tests for DOM element identity relationships."""

import unittest

from cbput.analyzers.javascript import (
    has_mapped_aria_assignment,
)


def analyze(body):
    script = (
        "(data) => {"
        "for (const [id, label] of Object.entries(data)) {"
        + body +
        "}}"
    )

    return has_mapped_aria_assignment(script)


LOOKUP = "const root = document.getElementById(id);"


class ElementIdentityTests(unittest.TestCase):

    def test_direct_reference(self):
        self.assertTrue(analyze(
            LOOKUP +
            "root.setAttribute('aria-label', label);"
        ))

    def test_variable_alias(self):
        self.assertTrue(analyze(
            LOOKUP +
            "const button = root;"
            "button.setAttribute('aria-label', label);"
        ))

    def test_nested_button(self):
        self.assertTrue(analyze(
            LOOKUP +
            "const button = root?.querySelector('button');"
            "button.setAttribute('aria-label', label);"
        ))

    def test_conditional_button_selection(self):
        self.assertTrue(analyze(
            LOOKUP +
            "const button = root?.matches('button')"
            "? root : root?.querySelector('button');"
            "if (button && label.trim()) {"
            "button.setAttribute('aria-label', label);"
            "}"
        ))

    def test_unrelated_receiver(self):
        self.assertFalse(analyze(
            LOOKUP +
            "other.setAttribute('aria-label', label);"
        ))

    def test_unrelated_alias(self):
        self.assertFalse(analyze(
            LOOKUP +
            "const button = other;"
            "button.setAttribute('aria-label', label);"
        ))

    def test_unrelated_conditional_branch(self):
        self.assertFalse(analyze(
            LOOKUP +
            "const button = root?.matches('button')"
            "? root : other?.querySelector('button');"
            "button.setAttribute('aria-label', label);"
        ))

    def test_reassigned_reference(self):
        self.assertFalse(analyze(
            "let root = document.getElementById(id);"
            "root = other;"
            "root.setAttribute('aria-label', label);"
        ))

    def test_shadowed_reference(self):
        self.assertFalse(analyze(
            LOOKUP +
            "if (condition) {"
            "const root = other;"
            "root.setAttribute('aria-label', label);"
            "}"
        ))

    def test_reassigned_label(self):
        self.assertFalse(analyze(
            LOOKUP +
            "label = unrelated;"
            "root.setAttribute('aria-label', label);"
        ))

    def test_reassigned_id(self):
        self.assertFalse(analyze(
            "id = unrelated;" +
            LOOKUP +
            "root.setAttribute('aria-label', label);"
        ))

    def test_nested_function(self):
        self.assertFalse(analyze(
            LOOKUP +
            "function example() {"
            "root.setAttribute('aria-label', label);"
            "}"
        ))

    def test_assignment_before_lookup(self):
        self.assertFalse(analyze(
            "root.setAttribute('aria-label', label);" +
            LOOKUP
        ))

    def test_unsupported_selector(self):
        self.assertFalse(analyze(
            LOOKUP +
            "const button = root.querySelector('div');"
            "button.setAttribute('aria-label', label);"
        ))


if __name__ == "__main__":
    unittest.main()
