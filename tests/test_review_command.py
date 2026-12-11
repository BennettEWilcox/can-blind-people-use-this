import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


@unittest.skipUnless(shutil.which("git"), "Git is required for correction review")
class ReviewCommandTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.workspace = Path(temp.name)
        self.project = self.workspace / "source"
        self.project.mkdir()
        self.file = self.project / "app.py"
        self.original = (
            'import gradio as gr\npanel = gr.Accordion(label="Details")\n'
            'trigger = gr.Button("!")\n'
            'trigger.click(lambda: gr.update(visible=False), outputs=panel)\n'
            'other = gr.Button("?")\n'
        )
        self.file.write_text(self.original, encoding="utf-8")

    def run_review(self, *args):
        return subprocess.run(
            [sys.executable, "-B", "-m", "cbput", "review-correction", str(self.project),
             "--file", "app.py", "--line", "3", *args],
            capture_output=True, text=True, check=False,
        )

    def export_patch(self):
        patch = self.workspace / "review.patch"
        response = self.run_review("--approve-name", "Hide Details", "--patch-output", str(patch))
        self.assertEqual(response.returncode, 0, response.stderr)
        return patch, json.loads(response.stdout)["patch_sha256"]

    def test_end_to_end_exact_approval_preserves_original_project(self):
        preview = self.run_review()
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertEqual(json.loads(preview.stdout)["proposed_name"], "Hide Details")
        patch, digest = self.export_patch()
        self.assertTrue(patch.read_bytes().startswith(b"diff --git"))
        destination = self.workspace / "corrected"
        response = self.run_review("--approve-name", "Hide Details", "--apply-to-copy", str(destination),
                                   "--approve-patch-sha256", digest)
        self.assertEqual(response.returncode, 0, response.stderr)
        verification = json.loads(response.stdout)["verification"]
        self.assertEqual((verification["findings_before"], verification["findings_after"]), (2, 1))
        self.assertEqual(self.file.read_text(encoding="utf-8"), self.original)
        self.assertIn("Hide Details", (destination / "app.py").read_text(encoding="utf-8"))

    def test_patch_hash_and_destination_are_checked_before_export(self):
        _, digest = self.export_patch()
        destination = self.workspace / "corrected"
        for arguments, message in (
            (("--apply-to-copy", str(destination)), "both a new destination"),
            (("--apply-to-copy", str(destination), "--approve-patch-sha256", "wrong"), "exact review patch hash"),
            (("--apply-to-copy", str(self.project / "copy"), "--approve-patch-sha256", digest),
             "outside the source checkout"),
        ):
            with self.subTest(arguments=arguments):
                response = self.run_review("--approve-name", "Hide Details", *arguments)
                self.assertEqual(response.returncode, 2)
                self.assertIn(message, response.stderr)
        self.assertFalse(destination.exists())
        self.assertFalse((self.project / "copy").exists())

    def test_never_overwrites_an_existing_destination_or_patch(self):
        patch, digest = self.export_patch()
        original_patch = patch.read_bytes()
        duplicate = self.run_review("--approve-name", "Hide Details", "--patch-output", str(patch))
        self.assertEqual(duplicate.returncode, 2)
        self.assertEqual(patch.read_bytes(), original_patch)
        existing = self.workspace / "already-present"
        existing.mkdir()
        marker = existing / "keep"
        marker.write_text("original", encoding="utf-8")
        response = self.run_review("--approve-name", "Hide Details", "--apply-to-copy", str(existing),
                                   "--approve-patch-sha256", digest)
        self.assertEqual(response.returncode, 2)
        self.assertEqual(marker.read_text(encoding="utf-8"), "original")
