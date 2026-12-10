"""Regression tests for remediation context."""
import ast
import unittest
from dataclasses import replace
from pathlib import Path
from cbput.analyzers.python import analyze_python
from cbput.analyzers.remediation_context import collect_control_context


class RemediationContextTests(unittest.TestCase):
    def context(self, source):
        tree = ast.parse("import gradio as gr\n" + source)
        findings = analyze_python(tree, Path("app.py"))
        self.assertEqual(len(findings), 1)
        return collect_control_context(tree, findings[0])

    def test_variable_and_constructor(self):
        result = self.context("save_btn = gr.Button(\"!\")")
        self.assertEqual(result.variable, "save_btn")
        self.assertEqual(result.constructor, "gr.Button")
        self.assertEqual(result.label, "!")

    def test_static_element_id(self):
        self.assertEqual(self.context("btn = gr.Button(\"!\", elem_id=\"save\")").element_id, "save")

    def test_dynamic_element_id(self):
        result = self.context("btn = gr.Button(\"!\", elem_id=f\"reset_{i}\")")
        self.assertEqual(result.element_id, "")
        self.assertIn("reset_", result.element_id_expression)
        self.assertIn("Element ID is not a direct string literal.", result.uncertainties)

    def test_keyword_label(self):
        self.assertEqual(self.context("btn = gr.Button(value=\"!\")").label, "!")

    def test_constant_label(self):
        self.assertEqual(self.context("ICON = \"!\"\nbtn = gr.Button(ICON)").label, "!")

    def test_css_classes(self):
        result = self.context("btn = gr.Button(\"!\", elem_classes=[\"hide-elem\", \"tool\"])")
        self.assertEqual(result.css_classes, ("hide-elem", "tool"))

    def test_css_string(self):
        self.assertEqual(self.context("btn = gr.Button(\"!\", elem_classes=\"tool\")").css_classes, ("tool",))

    def test_dynamic_css(self):
        self.assertIn("CSS classes are not fully resolved.", self.context("btn = gr.Button(\"!\", elem_classes=classes)").uncertainties)

    def test_visibility(self):
        self.assertEqual(self.context("btn = gr.Button(\"!\", visible=False)").visibility_expression, "False")

    def test_callback(self):
        result = self.context("btn = gr.Button(\"!\")\nbtn.click(fn=save)")
        self.assertEqual(len(result.callbacks), 1)
        self.assertEqual(result.callbacks[0].expression, "save")
        self.assertEqual(result.callbacks[0].event, "click")

    def test_positional_callback(self):
        self.assertEqual(self.context("btn = gr.Button(\"!\")\nbtn.click(save)").callbacks[0].expression, "save")

    def test_lambda_callback(self):
        self.assertIn("reset_block(i)", self.context("btn = gr.Button(\"!\")\nbtn.click(fn=lambda: reset_block(i))").callbacks[0].expression)

    def test_unrelated_receiver(self):
        self.assertEqual(self.context("btn = gr.Button(\"!\")\nother.click(fn=delete)").callbacks, ())

    def test_shadowed_receiver(self):
        self.assertEqual(self.context("btn = gr.Button(\"!\")\ndef unrelated(btn):\n    btn.click(fn=delete)").callbacks, ())

    def test_reassigned_receiver(self):
        self.assertEqual(self.context("btn = gr.Button(\"!\")\nbtn = other\nbtn.click(fn=delete)").callbacks, ())

    def test_unassigned_control(self):
        result = self.context("gr.Button(\"!\")")
        self.assertEqual(result.variable, "")
        self.assertIn("Unique control binding not established.", result.uncertainties)

    def test_existing_evidence_preserved(self):
        tree = ast.parse("import gradio as gr\nbtn = gr.Button(\"!\")")
        finding = analyze_python(tree, Path("app.py"))[0]
        finding = replace(finding, evidence="Existing naming mechanism detected.")
        self.assertEqual(collect_control_context(tree, finding).naming_evidence, finding.evidence)

    def test_wrong_location(self):
        tree = ast.parse("import gradio as gr\nbtn = gr.Button(\"!\")")
        finding = analyze_python(tree, Path("app.py"))[0]
        self.assertIsNone(collect_control_context(tree, replace(finding, line=99)))

    def test_unsupported_rule(self):
        tree = ast.parse("import gradio as gr\nbtn = gr.Button(\"!\")")
        finding = analyze_python(tree, Path("app.py"))[0]
        self.assertIsNone(collect_control_context(tree, replace(finding, rule_id="OTHER")))
