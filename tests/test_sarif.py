import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from cbput.models import ScanError, ScanResult
from cbput.reporters.sarif import render_sarif
from cbput.scanner import scan_path


class SarifTests(unittest.TestCase):
    def test_encodes_relative_uri_and_leaves_ast_byte_offset_as_metadata(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            file = root / "é space#test.py"
            file.write_text('import gradio as gr\nname = "é"; gr.Button("!")\n', encoding="utf-8")
            scan = scan_path(root)
            report = json.loads(render_sarif(scan, root))
        run, = report["runs"]
        result, = run["results"]
        location = result["locations"][0]["physicalLocation"]
        self.assertEqual(location["artifactLocation"], {
            "uri": "%C3%A9%20space%23test.py", "uriBaseId": "%SRCROOT%",
        })
        self.assertEqual(location["region"], {"startLine": 2})
        self.assertEqual(result["properties"]["sourceByteColumn"], scan.findings[0].column)
        self.assertEqual(run["tool"]["driver"]["rules"][result["ruleIndex"]]["id"], result["ruleId"])

    def test_scan_errors_mark_invocation_unsuccessful_without_creating_a_finding(self):
        root = Path.cwd()
        report = json.loads(render_sarif(ScanResult(errors=[ScanError("broken.py", "Cannot parse")]), root))
        run, = report["runs"]
        self.assertEqual(run["results"], [])
        invocation, = run["invocations"]
        self.assertFalse(invocation["executionSuccessful"])
        self.assertIn("Cannot parse", invocation["toolExecutionNotifications"][0]["message"]["text"])

    def test_cli_sarif_single_file_retains_finding_exit_code(self):
        with TemporaryDirectory() as temp:
            file = Path(temp) / "example.py"
            file.write_text('import gradio as gr\ngr.Button("!")\n', encoding="utf-8")
            run = subprocess.run(
                [sys.executable, "-B", "-m", "cbput", "scan", str(file), "--format", "sarif"],
                capture_output=True, text=True, check=False,
            )
        self.assertEqual(run.returncode, 1, run.stderr)
        report = json.loads(run.stdout)
        self.assertEqual(report["version"], "2.1.0")
        artifact = report["runs"][0]["results"][0]["locations"][0]["physicalLocation"]["artifactLocation"]
        self.assertEqual(artifact["uri"], "example.py")
