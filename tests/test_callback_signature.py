import ast
import unittest
from cbput.analyzers.context import ContextBindings
from cbput.analyzers.remediation_context import callback_signature

class CallbackSignatureTests(unittest.TestCase):
    def resolve(self, source):
        tree = ast.parse(source)
        return callback_signature(tree.body[-1].value, ContextBindings(tree))

    def test_named_function(self):
        result = self.resolve("def action(session): pass\naction")
        self.assertEqual(result["parameters"], ("session",))
        self.assertEqual(result["definition_line"], 1)

    def test_default_parameter(self):
        result = self.resolve("def action(session, method=None): pass\naction")
        self.assertEqual(result["defaults"], (("method", "None"),))

    def test_lambda(self):
        result = self.resolve("lambda session, i=0: session")
        self.assertEqual(result["parameters"], ("session", "i"))
        self.assertEqual(result["defaults"], (("i", "0"),))

    def test_async_function(self):
        result = self.resolve("async def action(session): pass\naction")
        self.assertEqual(result["parameters"], ("session",))

    def test_parameter_kinds(self):
        result = self.resolve("def action(a, /, b=1, *args, c=2, **kwargs): pass\naction")
        self.assertEqual(result["parameters"], ("a", "b", "args", "c", "kwargs"))
        self.assertEqual(result["defaults"], (("b", "1"), ("c", "2")))

    def test_unresolved_function(self):
        self.assertIn("uncertainties", self.resolve("unknown"))

    def test_reassigned_function(self):
        self.assertIn("uncertainties", self.resolve("def action(): pass\naction = other\naction"))

    def test_attribute_callback(self):
        self.assertIn("uncertainties", self.resolve("obj.action"))

from pathlib import Path
from cbput.analyzers.python import analyze_python
from cbput.analyzers.remediation_context import collect_control_context

class CallbackIntegrationTests(unittest.TestCase):
    def context(self, source):
        tree = ast.parse("import gradio as gr\n" + source)
        findings = analyze_python(tree, Path("app.py"))
        self.assertEqual(len(findings), 1)
        return collect_control_context(tree, findings[0])

    def test_keyword_event_arguments(self):
        result = self.context("def action(session): pass\nb = gr.Button(chr(43))\nb.click(fn=action, inputs=[session], outputs=[result])".replace("chr(43)", repr("+")))
        callback = result.callbacks[0]
        self.assertEqual(callback.inputs_expression, "[session]")
        self.assertEqual(callback.outputs_expression, "[result]")
        self.assertEqual(callback.parameters, ("session",))

    def test_positional_event_arguments(self):
        result = self.context("b = gr.Button(\"+\")\nb.click(action, [session], [result])")
        self.assertEqual(result.callbacks[0].inputs_expression, "[session]")
        self.assertEqual(result.callbacks[0].outputs_expression, "[result]")

    def test_shared_callback_distinct_inputs(self):
        result = self.context("def action(session, method=None): pass\nb = gr.Button(\"+\")\nb.click(action, [session])\nb.click(action, [session, method])")
        self.assertEqual(len(result.callbacks), 2)
        self.assertEqual(result.callbacks[0].inputs_expression, "[session]")
        self.assertEqual(result.callbacks[1].inputs_expression, "[session, method]")
        self.assertEqual(result.callbacks[1].defaults, (("method", "None"),))

    def test_unresolved_callback_context(self):
        result = self.context("b = gr.Button(\"+\")\nb.click(obj.action)")
        self.assertTrue(result.callbacks[0].uncertainties)
