"""Regression tests for reporting and CLI behavior."""

import json
import subprocess
import sys
import tempfile
import unittest

from pathlib import Path


class CLITests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source = self.root / "app.py"

        self.source.write_text(
            "import gradio as gr\n"
            "gr.Button('!', elem_id='play')\n",
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp.cleanup()

    def run_cli(self, *args):
        return subprocess.run(
            [
                sys.executable,
                "-m",
                "cbput",
                *map(str, args),
            ],
            capture_output=True,
            text=True,
            timeout=30, encoding="utf-8",
        )

    def test_help(self):
        result = self.run_cli("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("Exit codes", result.stdout)

    def test_version(self):
        result = self.run_cli("--version")
        self.assertEqual(result.returncode, 0)
        self.assertIn("CBPUT", result.stdout)

    def test_default_text(self):
        result = self.run_cli("scan", self.source)
        self.assertEqual(result.returncode, 1)
        self.assertIn("CBPUT-GR001", result.stdout)

    def test_json(self):
        result = self.run_cli(
            "scan", self.source, "--format", "json"
        )
        self.assertEqual(result.returncode, 1)
        report = json.loads(result.stdout)
        self.assertEqual(len(report["findings"]), 1)

    def test_markdown(self):
        result = self.run_cli(
            "scan", self.source, "--format", "markdown"
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn(
            "## Accessibility analysis summary",
            result.stdout,
        )
        self.assertIn("Suggested remediation", result.stdout)

    def test_high_confidence_filter(self):
        result = self.run_cli(
            "scan", self.source, "--confidence", "high"
        )
        self.assertEqual(result.returncode, 1)

    def test_low_confidence_filter(self):
        result = self.run_cli(
            "scan", self.source, "--confidence", "low"
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Reporting 0 of 1", result.stderr)

    def test_unresolved_filter(self):
        result = self.run_cli(
            "scan", self.source, "--status", "unresolved"
        )
        self.assertEqual(result.returncode, 1)

    def test_evidence_filter(self):
        result = self.run_cli(
            "scan", self.source,
            "--status", "evidence_detected",
        )
        self.assertEqual(result.returncode, 0)

    def test_combined_filters(self):
        result = self.run_cli(
            "scan", self.source,
            "--confidence", "high",
            "--status", "unresolved",
            "--format", "json",
        )
        self.assertEqual(result.returncode, 1)
        report = json.loads(result.stdout)
        self.assertEqual(len(report["findings"]), 1)

    def test_scan_error_preserved(self):
        self.source.write_text("def broken(", encoding="utf-8")

        result = self.run_cli(
            "scan", self.source,
            "--confidence", "low",
            "--format", "json",
        )

        self.assertEqual(result.returncode, 2)
        report = json.loads(result.stdout)
        self.assertEqual(len(report["errors"]), 1)

    def test_output_file(self):
        destination = self.root / "report.md"

        result = self.run_cli(
            "scan", self.source,
            "--format", "markdown",
            "--output", destination,
        )

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn(
            "Accessibility analysis summary",
            destination.read_text(encoding="utf-8"),
        )

    def test_existing_output_not_overwritten(self):
        destination = self.root / "report.md"
        destination.write_text("Preserve this content", encoding="utf-8")

        result = self.run_cli(
            "scan", self.source,
            "--output", destination,
        )

        self.assertEqual(result.returncode, 2)
        self.assertEqual(
            destination.read_text(encoding="utf-8"),
            "Preserve this content",
        )

    def test_source_not_overwritten(self):
        original = self.source.read_text(encoding="utf-8")

        result = self.run_cli(
            "scan", self.source,
            "--output", self.source,
        )

        self.assertEqual(result.returncode, 2)
        self.assertEqual(
            self.source.read_text(encoding="utf-8"), original
        )

    def test_invalid_source_limit(self):
        result = self.run_cli(
            "scan", self.source,
            "--max-source-mib", "0",
        )
        self.assertEqual(result.returncode, 2)

    def test_source_limit_enforced(self):
        self.source.write_text(
            "#" * (1048576 + 1), encoding="utf-8"
        )

        result = self.run_cli(
            "scan", self.source,
            "--max-source-mib", "1",
        )

        self.assertEqual(result.returncode, 2)
        self.assertIn(
            "exceeds size limit", result.stdout
        )

    def test_clean_source_exit_code(self):
        self.source.write_text("pass", encoding="utf-8")

        result = self.run_cli("scan", self.source)
        self.assertEqual(result.returncode, 0)

    def test_invalid_output_destination(self):
        result = self.run_cli(
            "scan", self.source,
            "--output",
            self.root / "missing" / "report.md",
        )
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
