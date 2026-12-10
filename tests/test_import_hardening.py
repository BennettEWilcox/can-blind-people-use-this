"""Regression tests for import provenance and ambiguity."""

import tempfile
import unittest
from pathlib import Path

from cbput.scanner import scan_path


class ImportHardeningTests(unittest.TestCase):

    def scan(self, files):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)

            for name, content in files.items():
                path = root / name
                path.parent.mkdir(
                    parents=True, exist_ok=True
                )
                path.write_text(content, encoding="utf-8")

            result = scan_path(root)
            self.assertEqual(result.errors, [])

            return [
                (item.confidence, item.remediation_status)
                for item in result.findings
            ]

    def test_wildcard_after_use(self):
        self.assertEqual(self.scan({
            "core.py": "import gradio as ui",
            "app.py": (
                "ui.Button('!')\n"
                "from core import *"
            ),
        }), [])

    def test_wildcard_before_use(self):
        self.assertEqual(self.scan({
            "core.py": "import gradio as ui",
            "app.py": (
                "from core import *\n"
                "ui.Button('!')"
            ),
        }), [("high", "unresolved")])

    def test_unknown_wildcard_private_alias(self):
        self.assertEqual(self.scan({
            "app.py": (
                "import gradio as _ui\n"
                "from unknown import *\n"
                "_ui.Button('!')"
            ),
        }), [])

    def test_conditional_wildcard_overwrite(self):
        self.assertEqual(self.scan({
            "core.py": "ui = unrelated",
            "app.py": (
                "import gradio as ui\n"
                "if enabled:\n"
                "    from core import *\n"
                "ui.Button('!')"
            ),
        }), [])

    def test_conditional_framework_import(self):
        self.assertEqual(self.scan({
            "app.py": (
                "if enabled:\n"
                "    import gradio as ui\n"
                "ui.Button('!')"
            ),
        }), [])

    def test_conditional_wildcard_import(self):
        self.assertEqual(self.scan({
            "core.py": "import gradio as ui",
            "app.py": (
                "if enabled:\n"
                "    from core import *\n"
                "ui.Button('!')"
            ),
        }), [])

    def test_dynamic_export_mutation(self):
        self.assertEqual(self.scan({
            "core.py": (
                "import gradio as ui\n"
                "__all__ = ['ui']\n"
                "__all__.clear()"
            ),
            "app.py": (
                "from core import *\n"
                "ui.Button('!')"
            ),
        }), [])

    def test_known_wildcard_overwrite(self):
        self.assertEqual(self.scan({
            "core.py": "ui = unrelated",
            "app.py": (
                "import gradio as ui\n"
                "from core import *\n"
                "ui.Button('!')"
            ),
        }), [])

    def test_wildcard_direct_button_after_use(self):
        self.assertEqual(self.scan({
            "core.py": "from gradio import Button",
            "app.py": (
                "Button('!')\n"
                "from core import *"
            ),
        }), [])

    def test_imported_alias_in_callback(self):
        self.assertEqual(self.scan({
            "core.py": "import gradio as ui",
            "app.py": """
from core import ui

ui.Button('!', elem_id='play')
ids = ['play']
data = ui.JSON()
trigger = ui.Button('Refresh')

def restore():
    return ui.update(
        value={i: labels[i] for i in ids}
    )

trigger.click(fn=restore, outputs=[data])

script = '''(data) => {
    for (const [id,label] of Object.entries(data)) {
        const button = document.getElementById(id);
        button.setAttribute('aria-label',label);
    }
}'''

data.change(inputs=[data], js=script)
""",
        }), [("high", "evidence_detected")])

    def test_wildcard_alias_in_callback(self):
        self.assertEqual(self.scan({
            "core.py": "import gradio as ui",
            "app.py": """
from core import *

ui.Button('!', elem_id='play')
ids = ['play']
data = ui.JSON()
trigger = ui.Button('Refresh')

def restore():
    return ui.update(
        value={i: labels[i] for i in ids}
    )

trigger.click(fn=restore, outputs=[data])

script = '''(data) => {
    for (const [id,label] of Object.entries(data)) {
        const button = document.getElementById(id);
        button.setAttribute('aria-label',label);
    }
}'''

data.change(inputs=[data], js=script)
""",
        }), [("high", "evidence_detected")])


if __name__ == "__main__":
    unittest.main()
