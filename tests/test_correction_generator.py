import ast
import unittest
from dataclasses import replace
from pathlib import Path
from cbput.analyzers.python import analyze_python
from cbput.correction_generator import generate_label_correction
from cbput.source_edits import preview_edits

class CorrectionGeneratorTests(unittest.TestCase):
    def finding(self, source):
        return analyze_python(ast.parse(source), Path("app.py"))[0]

    def check_manual(self, source, name="Reset block"):
        proposal = generate_label_correction(source, self.finding(source), name)
        self.assertEqual(proposal.disposition, "manual_review")
        self.assertEqual(proposal.edits, ())

    def test_positional_label(self):
        source = "import gradio as gr\nbutton = gr.Button(\"↺\")\n".encode()
        proposal = generate_label_correction(source, self.finding(source), "Reset block")
        self.assertEqual(proposal.disposition, "patch_candidate")
        self.assertEqual(preview_edits(source, proposal.edits, file="app.py"), b"import gradio as gr\nbutton = gr.Button(\x27Reset block\x27)\n")

    def test_keyword_label(self):
        source = b"import gradio as gr\nbutton = gr.Button(value=None, elem_id=\"reset\")\n"
        proposal = generate_label_correction(source, self.finding(source), "Reset block")
        self.assertEqual(proposal.disposition, "patch_candidate")
        self.assertIn(b"elem_id=\"reset\"", preview_edits(source, proposal.edits, file="app.py"))

    def test_invalid_names(self):
        source = b"import gradio as gr\nbutton = gr.Button(\"\")\n"
        for name in ("", " ", "!!!", " Reset", "Reset\nblock", None):
            with self.subTest(name=name):
                self.check_manual(source, name)

    def test_stale_finding(self):
        source = b"import gradio as gr\nbutton = gr.Button(\"\")\n"
        finding = replace(self.finding(source), line=99)
        self.assertEqual(generate_label_correction(source, finding, "Reset").disposition, "manual_review")

    def test_shared_constant(self):
        self.check_manual(b"import gradio as gr\nLABEL = \"\"\nbutton = gr.Button(LABEL)\n")

    def test_compound_literal(self):
        self.check_manual(b"import gradio as gr\nbutton = gr.Button(\"!\" \"?\")\n")

    def test_expanded_arguments(self):
        self.check_manual(b"import gradio as gr\nbutton = gr.Button(\"\", **options)\n")

    def test_low_confidence(self):
        self.check_manual(b"button = gr.Button(\"\")\n")

    def test_unicode_replacement(self):
        source = b"import gradio as gr\nbutton = gr.Button(\"\")\n"
        proposal = generate_label_correction(source, self.finding(source), "Réinitialiser")
        self.assertEqual(proposal.disposition, "patch_candidate")
        self.assertIn("Réinitialiser".encode(), preview_edits(source, proposal.edits, file="app.py"))

    def test_comment_preservation(self):
        source = b"import gradio as gr\nbutton = gr.Button(\"\")  # Keep this comment\n"
        proposal = generate_label_correction(source, self.finding(source), "Reset")
        self.assertEqual(proposal.disposition, "patch_candidate")
        self.assertTrue(preview_edits(source, proposal.edits, file="app.py").endswith(b"  # Keep this comment\n"))
