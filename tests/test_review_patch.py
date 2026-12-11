from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

from cbput.project_analysis import analyze_snapshot
from cbput.project_snapshot import capture_project
from cbput.review_patch import generate_review_patch
from cbput.source_edits import SourceEditError


@unittest.skipUnless(shutil.which("git"), "Git is required to generate and verify patches")
class ReviewPatchTests(unittest.TestCase):
    source = (
        b'import gradio as gr\r\n'
        b'panel = gr.Accordion(label="Details")\r\n'
        b'trigger = gr.Button("!")\r\n'
        b'trigger.click(lambda: gr.update(visible=False), outputs=panel)'
    )

    def test_patch_reconstructs_exact_bytes_in_a_disposable_copy(self):
        with TemporaryDirectory() as project, TemporaryDirectory() as review:
            file = Path(project) / "café.py"
            file.write_bytes(self.source)
            analysis = analyze_snapshot(capture_project(Path(project)))
            selected, = analysis.findings
            patch = generate_review_patch(analysis, selected, approved_name="Hide Details")
            self.assertEqual(patch.source_sha256, sha256(self.source).hexdigest())
            self.assertEqual(patch.sha256, sha256(patch.content).hexdigest())
            self.assertEqual(file.read_bytes(), self.source)
            copy = Path(review) / file.name
            copy.write_bytes(self.source)
            subprocess.run(["git", "apply", "--check", "-"], cwd=review, input=patch.content, check=True)
            self.assertEqual(copy.read_bytes(), self.source)
            subprocess.run(["git", "apply", "-"], cwd=review, input=patch.content, check=True)
            self.assertEqual(copy.read_bytes(), self.source.replace(b'"!"', repr("Hide Details").encode("utf-8")))
            self.assertEqual(sha256(copy.read_bytes()).hexdigest(), patch.corrected_sha256)

    def test_wrong_approval_and_stale_source_do_not_yield_patches(self):
        with TemporaryDirectory() as project:
            file = Path(project) / "app.py"
            file.write_bytes(self.source)
            analysis = analyze_snapshot(capture_project(Path(project)))
            selected, = analysis.findings
            with self.assertRaisesRegex(SourceEditError, "Explicit approval"):
                generate_review_patch(analysis, selected, approved_name="Show Details")
            file.write_bytes(self.source + b"\r\n# Changed")
            with self.assertRaisesRegex(SourceEditError, "stale"):
                generate_review_patch(analysis, selected, approved_name="Hide Details")
