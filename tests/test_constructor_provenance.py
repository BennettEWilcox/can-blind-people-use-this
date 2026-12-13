"""Constructor proof controls, independent of literal-edit eligibility."""

import ast
import unittest
from pathlib import Path

from cbput.analyzers.imports import ProjectImports


class ConstructorProofTests(unittest.TestCase):
    def proof(self, extra="", *, helper="", exports="", consumer=""):
        root = Path("/project")
        app = root / "lib/gradio.py"
        sources = {
            app: f"from lib.core import *\n{consumer}\ngr.Button('!')",
            root / "lib/core.py": f"import gradio as gr\nfrom lib import *\n{extra}",
            root / "lib/__init__.py": f"__all__ = ['other']\nother = 1\n{exports}",
            root / "helper.py": helper,
        }
        trees = {path: ast.parse(text) for path, text in sources.items()}
        index = ProjectImports(root, trees)
        return index.framework_module_proof(app, trees[app].body[-1].value.func.value)

    def test_three_files_with_read_only_annotations_and_membership(self):
        proof = self.proof(
            "def unload(req: gr.Request): pass\npresent = 'clock' in globals()",
            consumer="def build() -> gr.Blocks: pass\n"
                     "def select(evt: gr.SelectData) -> gr.update: pass\nmodel.eval()",
        )
        self.assertEqual(proof, tuple(Path("/project/lib") / name for name in
                                      ("__init__.py", "core.py", "gradio.py")))

    def test_reject_framework_mutations_and_escapes(self):
        for source in (
            "gr.components.Button = object",
            "components = gr.components\ncomponents.Button = object",
            "alias = globals().get('gr')\nalias.Button = object",
            "setattr(globals().get('gr'), 'Button', object)",
            "constructor = gr.Button\nconstructor.__init__ = object",
            "eval(\"setattr(gr, 'Button', object)\")",
            "from gradio import Button as B\nB.__init__ = object",
            "import gradio as g\ng.Button = object",
            "def f(): pass\nf.__globals__['gr'].Button = object",
            "from builtins import globals as ns\nns()['gr'].Button = object",
            "gr.Button.__setattr__('name', 1)",
            "del gr.components.Button",
        ):
            with self.subTest(source=source):
                self.assertIsNone(self.proof(source))

    def test_exclusion_list_must_remain_literal(self):
        self.assertIsNone(self.proof(exports="gr = object()\nglobals().get('__all__').append('gr')"))

    def test_imported_helper_can_change_the_same_module(self):
        helper = "import gradio as g\ng.Button = object"
        self.assertIsNone(self.proof("import helper", helper=helper))
        self.assertIsNotNone(self.proof(helper=helper))

    def test_helper_of_exclusion_module(self):
        self.assertIsNone(self.proof(exports="import helper",
                                     helper="from gradio import Button as B\nB.bad = 1"))

    def test_direct_import_with_local_side_effects(self):
        root = Path("/direct")
        app, helper = root / "app.py", root / "helper.py"
        main = ast.parse("import gradio as ui\nimport helper\nui.Button('!')")
        receiver = main.body[-1].value.func.value
        clean = ProjectImports(root, {app: main, helper: ast.parse("other = 1")})
        proof = clean.framework_module_proof(app, receiver)
        self.assertEqual(proof, (app,))
        self.assertEqual(clean.framework_import_scope(proof), (app, helper))
        changed = ProjectImports(root, {app: main, helper: ast.parse(
            "import gradio as g\ng.Button = object")})
        self.assertIsNone(changed.framework_module_proof(app, receiver))

    def test_indirect_framework_alias_and_namespace(self):
        self.assertIsNone(self.proof(consumer="from lib.core import gr as other\nother.Button = object"))
        self.assertIsNone(self.proof("def f(): pass\ngetattr(f, '__globals__')['gr'].Button = object"))

    def test_progress_base_does_not_allow_button_escape(self):
        self.assertIsNotNone(self.proof("class Progress(gr.Progress): pass"))
        self.assertIsNone(self.proof("class Custom(gr.Button): pass"))
