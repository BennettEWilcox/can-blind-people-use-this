import tempfile
import unittest
from pathlib import Path
from cbput.project_snapshot import capture_project
from cbput.project_analysis import analyze_snapshot
from cbput.project_corrections import generate_project_correction
from cbput.source_edits import SourceEditError

class ProjectCorrectionTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.source = self.root / "app.py"
        self.source.write_text("import gradio as gr\nbutton = gr.Button(None)\n", encoding="utf-8")

    def analyze(self):
        return analyze_snapshot(capture_project(self.root))

    def test_project_candidate(self):
        analysis = self.analyze()
        self.assertEqual(len(analysis.findings), 1)
        proposal = generate_project_correction(analysis, analysis.findings[0], "Reset")
        self.assertEqual(proposal.disposition, "patch_candidate", proposal.rationale)
        self.assertEqual(proposal.edits[0].replacement, b"\x27Reset\x27")

    def test_source_unchanged(self):
        original = self.source.read_bytes()
        analysis = self.analyze()
        generate_project_correction(analysis, analysis.findings[0], "Reset")
        self.assertEqual(self.source.read_bytes(), original)

    def test_stale_source(self):
        analysis = self.analyze()
        self.source.write_bytes(self.source.read_bytes() + b"# changed\n")
        proposal = generate_project_correction(analysis, analysis.findings[0], "Reset")
        self.assertEqual(proposal.disposition, "manual_review")
        self.assertIn("stale", proposal.rationale)

    def test_added_source(self):
        analysis = self.analyze()
        (self.root / "extra.py").write_text("x = 1\n")
        proposal = generate_project_correction(analysis, analysis.findings[0], "Reset")
        self.assertEqual(proposal.disposition, "manual_review")

    def test_invalid_source(self):
        (self.root / "invalid.py").write_text("def broken(")
        with self.assertRaises(SourceEditError):
            self.analyze()

    def test_size_limit(self):
        with self.assertRaises(SourceEditError):
            capture_project(self.root, max_source_bytes=1)

    def test_local_framework_collision(self):
        analysis = self.analyze()
        (self.root / "gradio.py").write_text("class Button: pass\n")
        proposal = generate_project_correction(analysis, analysis.findings[0], "Reset")
        self.assertEqual(proposal.disposition, "manual_review")

    def test_removed_source(self):
        extra = self.root / "extra.py"
        extra.write_text("x = 1\n")
        analysis = self.analyze()
        extra.unlink()
        proposal = generate_project_correction(analysis, analysis.findings[0], "Reset")
        self.assertEqual(proposal.disposition, "manual_review")

    def test_unrelated_project_finding(self):
        (self.root / "extra.py").write_text("import gradio as gr\nother = gr.Button(None)\n")
        analysis = self.analyze()
        self.assertEqual(len(analysis.findings), 2)
        proposal = generate_project_correction(analysis, analysis.findings[0], "Reset")
        self.assertEqual(proposal.disposition, "patch_candidate", proposal.rationale)

    def test_forged_fingerprint(self):
        from dataclasses import replace
        analysis = self.analyze()
        selected = replace(analysis.findings[0], source_sha256="0" * 64)
        forged = replace(analysis, findings=(selected,))
        proposal = generate_project_correction(forged, selected, "Reset")
        self.assertEqual(proposal.disposition, "manual_review")

    def test_same_line_findings(self):
        self.source.write_text("import gradio as gr\na = gr.Button(None); b = gr.Button(None)\n")
        analysis = self.analyze()
        self.assertEqual(len(analysis.findings), 2)
        proposal = generate_project_correction(analysis, analysis.findings[0], "Restore original text")
        self.assertEqual(proposal.disposition, "patch_candidate", proposal.rationale)

    def test_existing_local_framework(self):
        (self.root / "gradio.py").write_text("class Button: pass\n")
        analysis = self.analyze()
        for selected in analysis.findings:
            proposal = generate_project_correction(analysis, selected, "Reset")
            self.assertEqual(proposal.disposition, "manual_review")

    def test_total_size_limit(self):
        with self.assertRaises(SourceEditError):
            capture_project(self.root, max_total_bytes=1)

    def test_file_count_limit(self):
        (self.root / "extra.py").write_text("x = 1\n")
        with self.assertRaises(SourceEditError):
            capture_project(self.root, max_files=1)
