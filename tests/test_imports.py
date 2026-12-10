"""Regression tests for project-local import resolution."""

import tempfile
import unittest
from pathlib import Path

from cbput.scanner import scan_path


class ImportTests(unittest.TestCase):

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
                finding.confidence
                for finding in result.findings
            ]

    def test_explicit_reexport(self):
        self.assertEqual(self.scan({
            "core.py": "import gradio as ui",
            "app.py": (
                "from core import ui\n"
                "ui.Button('!')"
            ),
        }), ["high"])

    def test_renamed_reexport(self):
        self.assertEqual(self.scan({
            "core.py": "import gradio as ui",
            "app.py": (
                "from core import ui as toolkit\n"
                "toolkit.Button('!')"
            ),
        }), ["high"])

    def test_direct_button_reexport(self):
        self.assertEqual(self.scan({
            "core.py": "from gradio import Button",
            "app.py": (
                "from core import Button as Control\n"
                "Control('!')"
            ),
        }), ["high"])

    def test_wildcard_import(self):
        self.assertEqual(self.scan({
            "core.py": "import gradio as ui",
            "app.py": (
                "from core import *\n"
                "ui.Button('!')"
            ),
        }), ["high"])

    def test_relative_import(self):
        self.assertEqual(self.scan({
            "pkg/__init__.py": "",
            "pkg/core.py": "import gradio as ui",
            "pkg/app.py": (
                "from .core import ui\n"
                "ui.Button('!')"
            ),
        }), ["high"])

    def test_parent_relative_import(self):
        self.assertEqual(self.scan({
            "pkg/__init__.py": "",
            "pkg/core.py": "import gradio as ui",
            "pkg/sub/__init__.py": "",
            "pkg/sub/app.py": (
                "from ..core import ui\n"
                "ui.Button('!')"
            ),
        }), ["high"])

    def test_explicit_all(self):
        self.assertEqual(self.scan({
            "core.py": (
                "import gradio as _ui\n"
                "__all__ = ['_ui']"
            ),
            "app.py": (
                "from core import *\n"
                "_ui.Button('!')"
            ),
        }), ["high"])

    def test_excluded_export(self):
        self.assertEqual(self.scan({
            "core.py": (
                "import gradio as ui\n"
                "__all__ = []"
            ),
            "app.py": (
                "from core import *\n"
                "ui.Button('!')"
            ),
        }), [])

    def test_private_export(self):
        self.assertEqual(self.scan({
            "core.py": "import gradio as _ui",
            "app.py": (
                "from core import *\n"
                "_ui.Button('!')"
            ),
        }), [])

    def test_nested_import_not_exported(self):
        self.assertEqual(self.scan({
            "core.py": (
                "def load():\n"
                "    import gradio as ui"
            ),
            "app.py": (
                "from core import ui\n"
                "ui.Button('!')"
            ),
        }), [])

    def test_reassigned_export(self):
        self.assertEqual(self.scan({
            "core.py": (
                "import gradio as ui\n"
                "ui = other"
            ),
            "app.py": (
                "from core import ui\n"
                "ui.Button('!')"
            ),
        }), [])

    def test_dynamic_all(self):
        self.assertEqual(self.scan({
            "core.py": (
                "import gradio as ui\n"
                "__all__ = get_exports()"
            ),
            "app.py": (
                "from core import *\n"
                "ui.Button('!')"
            ),
        }), [])

    def test_circular_imports(self):
        self.assertEqual(self.scan({
            "first.py": "from second import *",
            "second.py": "from first import *",
            "app.py": (
                "from first import *\n"
                "ui.Button('!')"
            ),
        }), [])

    def test_local_framework_shadowing(self):
        self.assertEqual(self.scan({
            "gradio.py": "Button = other",
            "app.py": (
                "import gradio as ui\n"
                "ui.Button('!')"
            ),
        }), [])

    def test_multi_level_reexport(self):
        self.assertEqual(self.scan({
            "pkg/__init__.py": (
                "from .core import ui\n"
                "__all__ = ['ui']"
            ),
            "pkg/core.py": "import gradio as ui",
            "app.py": (
                "from pkg import *\n"
                "ui.Button('!')"
            ),
        }), ["high"])

    def test_benchmark_style_imports(self):
        self.assertEqual(self.scan({
            "lib/__init__.py": (
                "version = '1'\n"
                "__all__ = ['version']"
            ),
            "lib/core.py": (
                "import gradio as gr\n"
                "from lib import *"
            ),
            "lib/gradio.py": (
                "from lib.core import *\n"
                "def build():\n"
                "    gr.Button('!')"
            ),
        }), ["high"])

    def test_unknown_wildcard_overwrite(self):
        self.assertEqual(self.scan({
            "app.py": (
                "import gradio as ui\n"
                "from unknown import *\n"
                "ui.Button('!')"
            ),
        }), [])

    def test_imported_alias_shadowed_locally(self):
        self.assertEqual(self.scan({
            "core.py": "import gradio as ui",
            "app.py": (
                "from core import *\n"
                "def build(ui):\n"
                "    ui.Button('!')"
            ),
        }), [])


if __name__ == "__main__":
    unittest.main()
