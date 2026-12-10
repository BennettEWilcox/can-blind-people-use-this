import ast
import unittest
from pathlib import Path
from cbput.analyzers.python import analyze_python
from cbput.analyzers.imports import ProjectImports
from cbput.correction_generator import generate_label_correction
from cbput.source_edits import preview_edits

class CorrectionSafetyTests(unittest.TestCase):
    def proposal(self, code, bindings=None):
        source = code.encode("utf-8")
        finding = analyze_python(ast.parse(source), Path("app.py"))[0]
        return generate_label_correction(source, finding, "Reset block", imported_bindings=bindings)

    def manual(self, code):
        proposal = self.proposal(code)
        self.assertEqual(proposal.disposition, "manual_review")
        self.assertEqual(proposal.edits, ())

    def test_hidden(self):
        self.manual("import gradio as gr\nbtn = gr.Button(\"!\", visible=False)")

    def test_dynamic_visibility(self):
        self.manual("import gradio as gr\nbtn = gr.Button(\"!\", visible=enabled)")

    def test_custom_css(self):
        self.manual("import gradio as gr\nbtn = gr.Button(\"!\", elem_classes=[\"hide-elem\"])")

    def test_dynamic_css(self):
        self.manual("import gradio as gr\nbtn = gr.Button(\"!\", elem_classes=classes)")

    def test_dynamic_identifier(self):
        self.manual("import gradio as gr\nbtn = gr.Button(\"!\", elem_id=f\"reset_{i}\")")

    def test_duplicate_identifier(self):
        self.manual("import gradio as gr\na = gr.Button(\"!\", elem_id=\"reset\")\nb = gr.Button(\"Save\", elem_id=\"reset\")")

    def test_selector_reference(self):
        self.manual("import gradio as gr\nbtn = gr.Button(\"!\", elem_id=\"reset\")\njs = \"document.querySelector(\\\"#reset\\\").click()\"")

    def test_identifier_reference(self):
        self.manual("import gradio as gr\nbtn = gr.Button(\"!\", elem_id=\"reset\")\nids = [\"reset\"]")

    def test_framework_mutation(self):
        self.manual("import gradio as gr\ngr.Button = custom\nbtn = gr.Button(\"!\")")

    def test_conditional_import(self):
        self.manual("if enabled:\n    import gradio as gr\nbtn = gr.Button(\"!\")")

    def test_wildcard_import(self):
        self.manual("import gradio as gr\nfrom helpers import *\nbtn = gr.Button(\"!\")")

    def test_extra_positional_argument(self):
        self.manual("import gradio as gr\nbtn = gr.Button(\"!\", other)")

    def test_project_local_collision(self):
        path = Path("app.py")
        code = "import gradio as gr\nbtn = gr.Button(\"!\")"
        tree = ast.parse(code)
        imports = ProjectImports(Path("."), {path: tree, Path("gradio.py"): ast.parse("pass")})
        proposal = self.proposal(code, imports.framework_bindings(path, tree))
        self.assertEqual(proposal.disposition, "manual_review")
        self.assertEqual(proposal.edits, ())

    def test_explicit_visible(self):
        proposal = self.proposal("import gradio as gr\nbtn = gr.Button(\"!\", visible=True)")
        self.assertEqual(proposal.disposition, "patch_candidate")

    def test_empty_css(self):
        proposal = self.proposal("import gradio as gr\nbtn = gr.Button(\"!\", elem_classes=[])")
        self.assertEqual(proposal.disposition, "patch_candidate")

    def test_unrelated_finding_preserved(self):
        code = "import gradio as gr\na = gr.Button(\"!\")\nb = gr.Button(\"?\")"
        proposal = self.proposal(code)
        self.assertEqual(proposal.disposition, "patch_candidate")
        corrected = preview_edits(code.encode(), proposal.edits, file="app.py")
        self.assertEqual(len(analyze_python(ast.parse(corrected), Path("app.py"))), 1)

    def test_same_line_column_shift(self):
        code = "import gradio as gr\na = gr.Button(\"!\"); b = gr.Button(\"?\")"
        proposal = self.proposal(code)
        self.assertEqual(proposal.disposition, "patch_candidate")
        corrected = preview_edits(code.encode(), proposal.edits, file="app.py")
        self.assertEqual(len(analyze_python(ast.parse(corrected), Path("app.py"))), 1)
