"""Tests for the Gradio button accessibility rule."""

import ast
import unittest
from pathlib import Path

from cbput.rules.gradio import analyze_gradio


class GradioRuleTests(unittest.TestCase):

    def analyze(self, source):
        return analyze_gradio(
            ast.parse(source),
            Path("fixture.py"),
        )

    def test_symbol_only(self):
        findings = self.analyze(
            "import gradio as gr\n"
            "gr.Button('▶')"
        )
        self.assertEqual(len(findings), 1)

    def test_emoji_only(self):
        findings = self.analyze(
            "import gradio as gr\n"
            "gr.Button('🗑')"
        )
        self.assertEqual(len(findings), 1)

    def test_empty_label(self):
        self.assertEqual(len(self.analyze(
            "import gradio as gr\n"
            "gr.Button(value='')"
        )), 1)

    def test_whitespace_label(self):
        self.assertEqual(len(self.analyze(
            "import gradio as gr\n"
            "gr.Button('   ')"
        )), 1)

    def test_descriptive_label(self):
        self.assertEqual(self.analyze(
            "import gradio as gr\n"
            "gr.Button('Save document')"
        ), [])

    def test_symbol_with_text(self):
        self.assertEqual(self.analyze(
            "import gradio as gr\n"
            "gr.Button('▶ Play')"
        ), [])

    def test_non_english_label(self):
        self.assertEqual(self.analyze(
            "import gradio as gr\n"
            "gr.Button('保存')"
        ), [])

    def test_dynamic_label(self):
        self.assertEqual(self.analyze(
            "import gradio as gr\n"
            "gr.Button(value=labels['save'])"
        ), [])

    def test_custom_import_alias(self):
        self.assertEqual(len(self.analyze(
            "import gradio as gui\n"
            "gui.Button('✔')"
        )), 1)

    def test_direct_button_import(self):
        self.assertEqual(len(self.analyze(
            "from gradio import Button as B\n"
            "B('✖')"
        )), 1)

    def test_unrelated_button(self):
        self.assertEqual(self.analyze(
            "from tkinter import Button\n"
            "Button('▶')"
        ), [])

    def test_inferred_gradio(self):
        findings = self.analyze(
            "gr.Button('▶')"
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(
            findings[0].confidence, "low"
        )

    def test_element_id(self):
        findings = self.analyze(
            "import gradio as gr\n"
            "gr.Button('▶', elem_id='play_btn')"
        )
        self.assertIn(
            "play_btn", findings[0].message
        )

    def test_source_location(self):
        findings = self.analyze(
            "import gradio as gr\n"
            "gr.Button('▶')"
        )
        self.assertEqual(findings[0].line, 2)
        self.assertEqual(findings[0].column, 1)

    def test_initially_hidden_control(self):
        findings = self.analyze(
            "import gradio as gr\n"
            "gr.Button('▶', visible=False)"
        )
        self.assertEqual(len(findings), 1)

    def test_initially_disabled_control(self):
        findings = self.analyze(
            "import gradio as gr\n"
            "gr.Button('▶', interactive=False)"
        )
        self.assertEqual(len(findings), 1)


if __name__ == "__main__":
    unittest.main()
