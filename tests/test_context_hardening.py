import ast
import unittest
from dataclasses import replace
from pathlib import Path
from cbput.analyzers.python import analyze_python
from cbput.analyzers.remediation_context import collect_control_context

class ContextHardeningTests(unittest.TestCase):
    def tree(self, source):
        return ast.parse("import gradio as gr\n" + source)

    def context(self, source):
        tree = self.tree(source)
        finding = analyze_python(tree, Path("app.py"))[0]
        return collect_control_context(tree, finding)

    def test_decorated_callback(self):
        c = self.context("@wrapper\ndef action(session): pass\nb = gr.Button(\"+\")\nb.click(action)").callbacks[0]
        self.assertEqual(c.parameters, ("session",))
        self.assertIn("Decorated callback runtime signature may differ.", c.uncertainties)

    def test_none_callback(self):
        c = self.context("b = gr.Button(\"+\")\nb.click(fn=None)").callbacks[0]
        self.assertIn("No Python callback specified.", c.uncertainties)

    def test_expanded_positional_arguments(self):
        c = self.context("b = gr.Button(\"+\")\nb.click(action, *args)").callbacks[0]
        self.assertIn("Expanded event arguments are unresolved.", c.uncertainties)

    def test_expanded_keyword_arguments(self):
        c = self.context("b = gr.Button(\"+\")\nb.click(fn=action, **options)").callbacks[0]
        self.assertIn("Expanded event arguments are unresolved.", c.uncertainties)

    def test_combined_uncertainties(self):
        c = self.context("@wrapper\ndef action(): pass\nb = gr.Button(\"+\")\nb.click(action, **options)").callbacks[0]
        self.assertEqual(len(c.uncertainties), 2)

    def test_replaced_constructor(self):
        f = self.context("b = gr.Button(\"+\")").finding
        self.assertIsNone(collect_control_context(self.tree("b = unrelated(\"+\")"), f))

    def test_corrected_label(self):
        f = self.context("b = gr.Button(\"+\")").finding
        self.assertIsNone(collect_control_context(self.tree("b = gr.Button(\"Save\")"), f))

    def test_changed_element_id(self):
        f = self.context("b = gr.Button(\"+\", elem_id=\"old\")").finding
        self.assertIsNone(collect_control_context(self.tree("b = gr.Button(\"+\", elem_id=\"new\")"), f))

    def test_mismatched_confidence(self):
        f = self.context("b = gr.Button(\"+\")").finding
        self.assertIsNone(collect_control_context(self.tree("b = gr.Button(\"+\")"), replace(f, confidence="low")))

    def test_literal_assignment_preserved(self):
        self.assertEqual(self.context("ICON = \"+\"\nb = gr.Button(ICON)").label, "+")
