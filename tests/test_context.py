"""Regression tests for contextual remediation evidence."""

import ast
import unittest
from pathlib import Path

from cbput.analyzers.python import analyze_python


BASE = """
import gradio as gr

gr.Button('▶', elem_id='play')
gr.Button('✖', elem_id='cancel')

ids = ['play']
data = gr.JSON()\ntrigger = gr.Button('Refresh')\n\ndef restore():\n    return gr.update(value={i: labels[i] for i in ids})\n\ntrigger.click(fn=restore, outputs=[data])
"""

SCRIPT = """
script = '''
(data) => {
    for (const [id, label] of Object.entries(data)) {
        const button = document.getElementById(id);
        button.setAttribute('aria-label', label);
    }
}
'''
data.change(inputs=[data], js=script)
"""


class ContextTests(unittest.TestCase):

    def analyze(self, source):
        findings = analyze_python(
            ast.parse(source), Path("fixture.py")
        )
        return {
            item.element_id: item for item in findings
        }

    def test_original_findings_unresolved(self):
        findings = self.analyze(BASE)
        self.assertEqual(
            findings["play"].remediation_status,
            "unresolved",
        )

    def test_matching_element_evidence(self):
        findings = self.analyze(BASE + SCRIPT)
        self.assertEqual(
            findings["play"].remediation_status,
            "evidence_detected",
        )

    def test_unrelated_element_unresolved(self):
        findings = self.analyze(BASE + SCRIPT)
        self.assertEqual(
            findings["cancel"].remediation_status,
            "unresolved",
        )

    def test_unbound_script(self):
        source = SCRIPT.replace(
            "data.change(inputs=[data], js=script)", ""
        )
        findings = self.analyze(BASE + source)
        self.assertEqual(
            findings["play"].remediation_status,
            "unresolved",
        )

    def test_unrelated_aria_attribute(self):
        source = SCRIPT.replace(
            "'aria-label'", "'title'"
        )
        findings = self.analyze(BASE + source)
        self.assertEqual(
            findings["play"].remediation_status,
            "unresolved",
        )

    def test_missing_label_mapping(self):
        source = BASE.replace(
            "{i: labels[i] for i in ids}", "{}"
        )
        findings = self.analyze(source + SCRIPT)
        self.assertEqual(
            findings["play"].remediation_status,
            "unresolved",
        )

    def test_wrong_label_variable(self):
        source = SCRIPT.replace(
            "'aria-label', label",
            "'aria-label', unrelated",
        )
        findings = self.analyze(BASE + source)
        self.assertEqual(
            findings["play"].remediation_status,
            "unresolved",
        )

    def test_findings_are_preserved(self):
        findings = self.analyze(BASE + SCRIPT)
        self.assertEqual(len(findings), 2)

    def test_unrelated_collection_ignored(self):
        source = BASE + """
other_ids = ['cancel']
other_mapping = {i: labels[i] for i in other_ids}
"""
        findings = self.analyze(source + SCRIPT)
        self.assertEqual(
            findings["play"].remediation_status,
            "evidence_detected",
        )
        self.assertEqual(
            findings["cancel"].remediation_status,
            "unresolved",
        )

    def test_unbound_callback(self):
        source = BASE.replace(
            "trigger.click(fn=restore, outputs=[data])",
            "",
        )
        findings = self.analyze(source + SCRIPT)
        self.assertEqual(
            findings["play"].remediation_status,
            "unresolved",
        )

    def test_unrelated_event_input(self):
        source = SCRIPT.replace(
            "inputs=[data]", "inputs=[other]"
        )
        findings = self.analyze(BASE + source)
        self.assertEqual(
            findings["play"].remediation_status,
            "unresolved",
        )

    def test_wrong_callback_output(self):
        source = BASE.replace(
            "outputs=[data]", "outputs=[other]"
        )
        findings = self.analyze(source + SCRIPT)
        self.assertEqual(
            findings["play"].remediation_status,
            "unresolved",
        )

    def test_named_output_sequence(self):
        source = BASE.replace(
            "trigger.click(fn=restore, outputs=[data])",
            "outputs = [data]\n"
            "trigger.click(fn=restore, outputs=outputs)",
        )
        findings = self.analyze(source + SCRIPT)
        self.assertEqual(
            findings["play"].remediation_status,
            "evidence_detected",
        )

    def test_tuple_return_correct_position(self):
        source = BASE.replace(
            "return gr.update", "return None, gr.update"
        ).replace(
            "outputs=[data]", "outputs=[other, data]"
        )
        findings = self.analyze(source + SCRIPT)
        self.assertEqual(
            findings["play"].remediation_status,
            "evidence_detected",
        )

    def test_tuple_return_wrong_position(self):
        source = BASE.replace(
            "return gr.update", "return None, gr.update"
        ).replace(
            "outputs=[data]", "outputs=[data, other]"
        )
        findings = self.analyze(source + SCRIPT)
        self.assertEqual(
            findings["play"].remediation_status,
            "unresolved",
        )

    def test_output_count_mismatch(self):
        source = BASE.replace(
            "outputs=[data]", "outputs=[data, other]"
        )
        findings = self.analyze(source + SCRIPT)
        self.assertEqual(
            findings["play"].remediation_status,
            "unresolved",
        )

    def test_chained_callback(self):
        source = BASE.replace(
            "trigger.click(fn=restore, outputs=[data])",
            "trigger.click(fn=prepare).then("
            "fn=restore, outputs=[data])",
        )
        findings = self.analyze(source + SCRIPT)
        self.assertEqual(
            findings["play"].remediation_status,
            "evidence_detected",
        )

    def test_duplicate_input_component(self):
        source = SCRIPT.replace(
            "inputs=[data]", "inputs=[data, data]"
        )
        findings = self.analyze(BASE + source)
        self.assertEqual(
            findings["play"].remediation_status,
            "unresolved",
        )

    def test_multiple_return_paths(self):
        source = BASE.replace(
            "def restore():",
            "def restore():\n"
            "    if condition:\n"
            "        return None",
        )
        findings = self.analyze(source + SCRIPT)
        self.assertEqual(
            findings["play"].remediation_status,
            "unresolved",
        )

    def test_multiple_connected_collections(self):
        source = BASE + """
other_ids = ['cancel']

def restore_other():
    return gr.update(
        value={i: labels[i] for i in other_ids}
    )

trigger.click(fn=restore_other, outputs=[data])
"""
        findings = self.analyze(source + SCRIPT)
        self.assertTrue(all(
            item.remediation_status == "unresolved"
            for item in findings.values()
        ))


    def analyze_fallback(
        self, fallback, expected, multiple=False
    ):
        source = BASE.replace(
            "def restore():",
            "def restore():\n"
            "    if condition:\n"
            f"        return {fallback}",
        )

        if multiple:
            source = source.replace(
                "return gr.update(value=",
                "return None, gr.update(value=",
            ).replace(
                "outputs=[data]",
                "outputs=[other, data]",
            )

        source += "\noutputs = [other, data]\n"

        findings = self.analyze(source + SCRIPT)

        self.assertEqual(
            findings["play"].remediation_status,
            expected,
        )

    def test_empty_update_fallback(self):
        self.analyze_fallback(
            "gr.update()", "evidence_detected"
        )

    def test_skip_fallback(self):
        self.analyze_fallback(
            "gr.skip()", "evidence_detected"
        )

    def test_no_update_tuple(self):
        self.analyze_fallback(
            "(gr.update(), gr.skip())",
            "evidence_detected",
            multiple=True,
        )

    def test_generated_no_update_tuple(self):
        self.analyze_fallback(
            "tuple([gr.update() for _ in "
            "range(len(outputs))])",
            "evidence_detected",
            multiple=True,
        )

    def test_generated_wrong_output_count(self):
        self.analyze_fallback(
            "tuple([gr.update() for _ in "
            "range(len([data]))])",
            "unresolved",
            multiple=True,
        )

    def test_generated_filtered_no_update(self):
        self.analyze_fallback(
            "tuple([gr.update() for _ in "
            "range(len(outputs)) if condition])",
            "unresolved",
            multiple=True,
        )

    def test_value_replacing_fallback(self):
        self.analyze_fallback(
            "gr.update(value={})",
            "unresolved",
        )

    def test_no_update_wrong_arity(self):
        self.analyze_fallback(
            "gr.update()",
            "unresolved",
            multiple=True,
        )


    def test_correct_javascript_parameter_position(self):
        source = SCRIPT.replace(
            "(data) =>", "(other, data) =>"
        ).replace(
            "inputs=[data]", "inputs=[other, data]"
        )
        findings = self.analyze(BASE + source)
        self.assertEqual(
            findings["play"].remediation_status,
            "evidence_detected",
        )

    def test_wrong_javascript_parameter_position(self):
        source = SCRIPT.replace(
            "(data) =>", "(data, other) =>"
        ).replace(
            "inputs=[data]", "inputs=[other, data]"
        )
        findings = self.analyze(BASE + source)
        self.assertEqual(
            findings["play"].remediation_status,
            "unresolved",
        )


if __name__ == "__main__":
    unittest.main()
