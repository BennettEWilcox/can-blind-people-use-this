from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from cbput.project_analysis import analyze_snapshot
from cbput.project_corrections import generate_recommended_project_correction
from cbput.project_snapshot import capture_project


class RecommendedCorrectionTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "app.py"
        self.source = (
            'import gradio as gr\n'
            'panel = gr.Accordion(label="Details")\n'
            'trigger = gr.Button("!")\n'
            'trigger.click(lambda: gr.update(visible=False), outputs=panel)\n'
        )
        self.path.write_text(self.source, encoding="utf-8")

    def analyze(self):
        analysis = analyze_snapshot(capture_project(self.path.parent))
        selected, = analysis.findings
        return analysis, selected

    def test_name_without_exact_approval_can_be_reviewed_but_has_no_edits(self):
        analysis, selected = self.analyze()
        for approved_name in (None, "Show Details"):
            with self.subTest(approved_name=approved_name):
                proposal = generate_recommended_project_correction(analysis, selected, approved_name=approved_name)
                self.assertEqual(proposal.disposition, "manual_review")
                self.assertEqual(proposal.proposed_name, "Hide Details")
                self.assertEqual(proposal.edits, ())

    def test_exact_approval_still_uses_existing_validation_and_leaves_files_unchanged(self):
        analysis, selected = self.analyze()
        proposal = generate_recommended_project_correction(analysis, selected, approved_name="Hide Details")
        self.assertEqual(proposal.disposition, "patch_candidate", proposal.rationale)
        self.assertEqual(len(proposal.edits), 1)
        self.assertEqual(self.path.read_text(encoding="utf-8"), self.source)

    def test_stale_source_withholds_edits(self):
        analysis, selected = self.analyze()
        self.path.write_text(self.source.replace("False", "True"), encoding="utf-8")
        proposal = generate_recommended_project_correction(analysis, selected, approved_name="Hide Details")
        self.assertEqual(proposal.edits, ())
        self.assertIn("stale", proposal.rationale)

    def test_proxy_uncertainty_withholds_edits_even_with_an_approved_name(self):
        self.path.write_text(self.source.replace('gr.Button("!")', 'gr.Button("!", visible=False)'), encoding="utf-8")
        analysis, selected = self.analyze()
        proposal = generate_recommended_project_correction(analysis, selected, approved_name="Hide Details")
        self.assertEqual(proposal.edits, ())
        self.assertEqual(proposal.proposed_name, "")
