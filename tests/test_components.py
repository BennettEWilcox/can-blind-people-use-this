"""Tests for inherited buttons and literal label bindings."""

import tempfile
import unittest
from pathlib import Path

from cbput.scanner import scan_path


class ComponentTests(unittest.TestCase):

    def scan(self, source, extra=None):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)

            files = {"app.py": source}
            files.update(extra or {})

            for name, content in files.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")

            result = scan_path(root)
            self.assertEqual(result.errors, [])
            return [item.confidence for item in result.findings]

    def test_inherited_constructor(self):
        self.assertEqual(self.scan(
            "import gradio as gr\n"
            "class Tool(gr.Button): pass\n"
            "Tool('!')"
        ), ["high"])

    def test_imported_subclass(self):
        self.assertEqual(self.scan(
            "from controls import Tool\nTool('!')",
            {"controls.py":
                "import gradio as gr\n"
                "class Tool(gr.Button): pass\n"}
        ), ["high"])

    def test_renamed_imported_subclass(self):
        self.assertEqual(self.scan(
            "from controls import Tool as Icon\nIcon('!')",
            {"controls.py":
                "from gradio import Button\n"
                "class Tool(Button): pass\n"}
        ), ["high"])

    def test_multilevel_subclass(self):
        self.assertEqual(self.scan(
            "import gradio as gr\n"
            "class Base(gr.Button): pass\n"
            "class Tool(Base): pass\n"
            "Tool('!')"
        ), ["high"])

    def test_forwarded_constructor(self):
        self.assertEqual(self.scan(
            "import gradio as gr\n"
            "class Form: pass\n"
            "class Tool(Form, gr.Button):\n"
            "    def __init__(self, *args, **kwargs):\n"
            "        classes = kwargs.pop('elem_classes', [])\n"
            "        super().__init__(*args, "
            "elem_classes=['tool', *classes], **kwargs)\n"
            "Tool('!')"
        ), ["high"])

    def test_rewritten_constructor(self):
        self.assertEqual(self.scan(
            "import gradio as gr\n"
            "class Tool(gr.Button):\n"
            "    def __init__(self, value):\n"
            "        super().__init__('Save')\n"
            "Tool('!')"
        ), [])

    def test_unrelated_class(self):
        self.assertEqual(self.scan(
            "class Tool: pass\nTool('!')"
        ), [])

    def test_shadowed_subclass(self):
        self.assertEqual(self.scan(
            "import gradio as gr\n"
            "class Tool(gr.Button): pass\n"
            "def build(Tool):\n"
            "    Tool('!')"
        ), [])

    def test_reassigned_subclass(self):
        self.assertEqual(self.scan(
            "import gradio as gr\n"
            "class Tool(gr.Button): pass\n"
            "Tool = other\nTool('!')"
        ), [])

    def test_decorated_subclass(self):
        self.assertEqual(self.scan(
            "import gradio as gr\n"
            "@replace\n"
            "class Tool(gr.Button): pass\n"
            "Tool('!')"
        ), [])

    def test_literal_constant(self):
        self.assertEqual(self.scan(
            "import gradio as gr\n"
            "refresh_symbol = '🔄'\n"
            "gr.Button(refresh_symbol)"
        ), ["high"])

    def test_readable_constant(self):
        self.assertEqual(self.scan(
            "import gradio as gr\n"
            "label = 'Refresh'\n"
            "gr.Button(label)"
        ), [])

    def test_reassigned_constant(self):
        self.assertEqual(self.scan(
            "import gradio as gr\n"
            "label = '!'\n"
            "label = 'Save'\n"
            "gr.Button(label)"
        ), [])

    def test_shadowed_constant(self):
        self.assertEqual(self.scan(
            "import gradio as gr\n"
            "label = '!'\n"
            "def build(label):\n"
            "    gr.Button(label)"
        ), [])

    def test_constant_after_use(self):
        self.assertEqual(self.scan(
            "import gradio as gr\n"
            "gr.Button(label)\n"
            "label = '!'"
        ), [])

    def test_local_constant(self):
        self.assertEqual(self.scan(
            "import gradio as gr\n"
            "def build():\n"
            "    label = '!'\n"
            "    gr.Button(label)"
        ), ["high"])


    def test_conditional_constant(self):
        self.assertEqual(self.scan(
            "import gradio as gr\n"
            "if enabled:\n"
            "    label = '!'\n"
            "gr.Button(label)"
        ), [])

    def test_conditional_local_constant(self):
        self.assertEqual(self.scan(
            "import gradio as gr\n"
            "def build():\n"
            "    if enabled:\n"
            "        label = '!'\n"
            "    gr.Button(label)"
        ), [])

    def test_constructor_overriding_mixin(self):
        self.assertEqual(self.scan(
            "import gradio as gr\n"
            "class Mixin:\n"
            "    def __init__(self, value): pass\n"
            "class Tool(Mixin, gr.Button): pass\n"
            "Tool('!')"
        ), [])

    def test_unknown_mixin(self):
        self.assertEqual(self.scan(
            "import gradio as gr\n"
            "from external import Mixin\n"
            "class Tool(Mixin, gr.Button): pass\n"
            "Tool('!')"
        ), [])

    def test_custom_new(self):
        self.assertEqual(self.scan(
            "import gradio as gr\n"
            "class Tool(gr.Button):\n"
            "    def __new__(cls, *args, **kwargs):\n"
            "        return other\n"
            "Tool('!')"
        ), [])

    def test_side_effect_in_forwarded_classes(self):
        self.assertEqual(self.scan(
            "import gradio as gr\n"
            "class Tool(gr.Button):\n"
            "    def __init__(self, *args, **kwargs):\n"
            "        super().__init__(*args, "
            "elem_classes=mutate(kwargs), **kwargs)\n"
            "Tool('!')"
        ), [])

    def test_async_constructor(self):
        self.assertEqual(self.scan(
            "import gradio as gr\n"
            "class Tool(gr.Button):\n"
            "    async def __init__(self, *args, **kwargs):\n"
            "        super().__init__(*args, **kwargs)\n"
            "Tool('!')"
        ), [])

    def test_passive_mixin_with_method(self):
        self.assertEqual(self.scan(
            "import gradio as gr\n"
            "class Form:\n"
            "    def get_expected_parent(self):\n"
            "        return gr.components.Form\n"
            "class Tool(Form, gr.Button): pass\n"
            "Tool('!')"
        ), ["high"])


if __name__ == "__main__":
    unittest.main()
