"""Test isolation of cross-language accessibility evidence."""

import ast
import textwrap
import unittest
from pathlib import Path

from cbput.analyzers.python import analyze_python


BASE = """
import gradio as gr

gr.Button('!', elem_id='play')
ids = ['play']
data = gr.JSON()
trigger = gr.Button('Refresh')

def restore():
    return gr.update(value={i: labels[i] for i in ids})

trigger.click(fn=restore, outputs=[data])

script = '''(data) => {
    for (const [id,label] of Object.entries(data)) {
        const button = document.getElementById(id);
        button.setAttribute('aria-label',label);
    }
}'''

data.change(inputs=[data], js=script)
"""


class ScopedContextTests(unittest.TestCase):

    def scan(self, source):
        return analyze_python(
            ast.parse(source),
            Path("scoped_context.py"),
        )

    def statuses(self, source):
        return [
            finding.remediation_status
            for finding in self.scan(source)
        ]

    def test_module_scope(self):
        self.assertEqual(
            self.statuses(BASE),
            ["evidence_detected"],
        )

    def test_enclosing_function(self):
        source = (
            "def build():\n"
            + textwrap.indent(BASE, "    ")
        )
        self.assertEqual(
            self.statuses(source),
            ["evidence_detected"],
        )

    def test_unrelated_duplicate_assignment(self):
        source = BASE + """
def unrelated():
    ids = ['other']
"""
        self.assertEqual(
            self.statuses(source),
            ["evidence_detected"],
        )

    def test_unrelated_duplicate_callback(self):
        source = BASE + """
def unrelated():
    def restore():
        return None
"""
        self.assertEqual(
            self.statuses(source),
            ["evidence_detected"],
        )

    def test_shadowed_callback(self):
        source = BASE.replace(
            "trigger.click(fn=restore, outputs=[data])",
            "def register(restore):\n"
            "    trigger.click(fn=restore, outputs=[data])",
        )
        self.assertEqual(
            self.statuses(source),
            ["unresolved"],
        )

    def test_shadowed_collection(self):
        source = BASE.replace(
            "def restore():",
            "def restore():\n"
            "    ids = ['other']",
        )
        self.assertEqual(
            self.statuses(source),
            ["unresolved"],
        )

    def test_shadowed_component(self):
        source = BASE.replace(
            "data.change(inputs=[data], js=script)",
            "def register(data):\n"
            "    data.change(inputs=[data], js=script)",
        )
        self.assertEqual(
            self.statuses(source),
            ["unresolved"],
        )

    def test_shadowed_javascript(self):
        source = BASE.replace(
            "data.change(inputs=[data], js=script)",
            "def register(script):\n"
            "    data.change(inputs=[data], js=script)",
        )
        self.assertEqual(
            self.statuses(source),
            ["unresolved"],
        )

    def test_duplicate_element_id_other_scope(self):
        source = BASE + """
def unrelated():
    gr.Button('!', elem_id='play')
"""
        self.assertEqual(
            self.statuses(source),
            ["evidence_detected", "unresolved"],
        )

    def test_reassigned_component(self):
        source = BASE.replace(
            "data.change(inputs=[data], js=script)",
            "data = gr.JSON()\n"
            "data.change(inputs=[data], js=script)",
        )
        self.assertEqual(
            self.statuses(source),
            ["unresolved"],
        )

    def test_shadowed_gradio_update(self):
        source = BASE.replace(
            "def restore():",
            "def restore(gr):",
        )
        self.assertEqual(
            self.statuses(source),
            ["unresolved"],
        )


if __name__ == "__main__":
    unittest.main()
