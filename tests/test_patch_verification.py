from dataclasses import replace
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from cbput.patch_verification import verify_patch_in_copy
from cbput.project_analysis import analyze_snapshot
from cbput.project_snapshot import capture_project
from cbput.review_patch import generate_review_patch
from cbput.source_edits import SourceEditError


@unittest.skipUnless(shutil.which("git"), "Git is required for disposable verification")
class PatchVerificationTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.file = self.root / "app.py"
        self.source = (
            b'import gradio as gr\n'
            b'panel = gr.Accordion(label="Details")\n'
            b'trigger = gr.Button("!")\n'
            b'trigger.click(lambda: gr.update(visible=False), outputs=panel)\n'
            b'other = gr.Button("?")\n'
        )
        self.file.write_bytes(self.source)
        self.analysis = analyze_snapshot(capture_project(self.root))
        self.selected = next(item for item in self.analysis.findings if item.finding.line == 3)
        self.patch = generate_review_patch(self.analysis, self.selected, approved_name="Hide Details")

    def test_approved_patch_changes_only_the_disposable_copy(self):
        verification = verify_patch_in_copy(
            self.analysis, self.selected, self.patch, approved_patch_sha256=self.patch.sha256,
        )
        self.assertEqual((verification.findings_before, verification.findings_after), (2, 1))
        self.assertEqual(verification.files_checked, 1)
        self.assertEqual(self.file.read_bytes(), self.source)

    def test_approval_for_other_content_is_rejected(self):
        with self.assertRaisesRegex(SourceEditError, "exact review patch hash"):
            verify_patch_in_copy(self.analysis, self.selected, self.patch, approved_patch_sha256="wrong")

    def test_even_an_approved_hash_cannot_bypass_reproduction(self):
        changed = replace(self.patch, content=self.patch.content.replace(b"Hide Details", b"Show Details"))
        with self.assertRaisesRegex(SourceEditError, "could not be reproduced"):
            verify_patch_in_copy(self.analysis, self.selected, changed, approved_patch_sha256=changed.sha256)
