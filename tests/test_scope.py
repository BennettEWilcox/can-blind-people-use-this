"""Regression tests for Python lexical binding resolution."""

import ast
import unittest
from pathlib import Path

from cbput.analyzers.python import analyze_python


class ScopeTests(unittest.TestCase):

    def scan(self, source):
        return analyze_python(
            ast.parse(source),
            Path("scope_fixture.py"),
        )

    def test_module_import(self):
        findings = self.scan(
            "import gradio as ui\n"
            "ui.Button('!')\n"
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].confidence, "high")

    def test_enclosing_import(self):
        findings = self.scan(
            "def outer():\n"
            "    import gradio as ui\n"
            "    def inner():\n"
            "        ui.Button('!')\n"
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].confidence, "high")

    def test_unrelated_function_import(self):
        self.assertEqual(
            self.scan(
                "def first():\n"
                "    import gradio as ui\n"
                "def second():\n"
                "    ui.Button('!')\n"
            ),
            [],
        )

    def test_parameter_shadowing(self):
        self.assertEqual(
            self.scan(
                "import gradio as gr\n"
                "def build(gr):\n"
                "    gr.Button('!')\n"
            ),
            [],
        )

    def test_local_assignment_shadowing(self):
        self.assertEqual(
            self.scan(
                "import gradio as gr\n"
                "def build():\n"
                "    gr = other\n"
                "    gr.Button('!')\n"
            ),
            [],
        )

    def test_module_reassignment(self):
        self.assertEqual(
            self.scan(
                "import gradio as gr\n"
                "gr = other\n"
                "gr.Button('!')\n"
            ),
            [],
        )

    def test_direct_import_shadowing(self):
        self.assertEqual(
            self.scan(
                "from gradio import Button\n"
                "def build(Button):\n"
                "    Button('!')\n"
            ),
            [],
        )

    def test_unrelated_module_alias(self):
        self.assertEqual(
            self.scan(
                "import other as gr\n"
                "gr.Button('!')\n"
            ),
            [],
        )

    def test_inferred_import_preserved(self):
        findings = self.scan(
            "from lib.core import *\n"
            "def build():\n"
            "    gr.Button('!')\n"
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].confidence, "low")

    def test_lambda_parameter_shadowing(self):
        self.assertEqual(
            self.scan(
                "import gradio as gr\n"
                "build = lambda gr: gr.Button('!')\n"
            ),
            [],
        )

    def test_comprehension_shadowing(self):
        self.assertEqual(
            self.scan(
                "import gradio as gr\n"
                "items = [gr.Button('!') for gr in objects]\n"
            ),
            [],
        )

    def test_import_after_call(self):
        self.assertEqual(
            self.scan(
                "ui.Button('!')\n"
                "import gradio as ui\n"
            ),
            [],
        )


if __name__ == "__main__":
    unittest.main()
