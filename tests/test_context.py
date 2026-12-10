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
mapping = {i: labels[i] for i in ids}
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
            "mapping = {i: labels[i] for i in ids}", ""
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

    def test_ambiguous_collections(self):
        source = BASE + """
other_ids = ['cancel']
other_mapping = {i: labels[i] for i in other_ids}
"""
        findings = self.analyze(source + SCRIPT)
        self.assertTrue(all(
            item.remediation_status == "unresolved"
            for item in findings.values()
        ))


if __name__ == "__main__":
    unittest.main()
