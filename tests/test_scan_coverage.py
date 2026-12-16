"""Regression tests for explicit source-analysis coverage."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from cbput.scanner import discover_sources, scan_path
from cbput.reporters.filters import filter_result
from cbput.reporters.json import render_json
from cbput.reporters.markdown import render_markdown
from cbput.reporters.sarif import render_sarif
from cbput.reporters.text import render_text


class CoverageTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def write(self, name, content="pass"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def report(self, path=None):
        return json.loads(
            render_json(scan_path(path or self.root))
        )

    def coverage(self, path=None):
        return self.report(path)["coverage"]

    def cli(self, *args):
        return subprocess.run(
            [
                sys.executable, "-B", "-m", "cbput",
                "scan", *map(str, args)
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )

    def test_complete_python(self):
        self.write("app.py")
        coverage = self.coverage()
        self.assertEqual(coverage["status"], "complete")
        self.assertEqual(coverage["candidate_files"], 1)
        self.assertEqual(coverage["analyzed_files"], 1)
        self.assertEqual(coverage["unsupported_files"], 0)

    def test_explicit_css_unsupported(self):
        path = self.write("style.css", "button { color: red; }")
        coverage = self.coverage(path)
        self.assertEqual(coverage["status"], "unsupported")
        self.assertEqual(coverage["candidate_files"], 1)
        self.assertEqual(coverage["analyzed_files"], 0)
        self.assertEqual(coverage["unsupported_files"], 1)

    def test_explicit_javascript_unsupported(self):
        path = self.write("app.js", "const x = 1;")
        coverage = self.coverage(path)
        self.assertEqual(coverage["status"], "unsupported")
        self.assertEqual(coverage["unsupported_files"], 1)

    def test_explicit_unknown_extension(self):
        path = self.write("source.unknown")
        self.assertEqual(
            self.coverage(path)["status"], "unsupported"
        )

    def test_mixed_project(self):
        self.write("app.py")
        self.write("index.html", "<button></button>")
        self.write("app.js", "const x = 1;")
        coverage = self.coverage()
        self.assertEqual(coverage["status"], "partial")
        self.assertEqual(coverage["candidate_files"], 3)
        self.assertEqual(coverage["analyzed_files"], 2)
        self.assertEqual(coverage["unsupported_files"], 1)

    def test_empty_directory(self):
        self.assertEqual(
            self.coverage()["status"],
            "no_applicable_sources",
        )

    def test_documentation_only(self):
        self.write("README.md", "# Documentation")
        self.write("notes.txt", "Notes")
        self.assertEqual(
            self.coverage()["status"],
            "no_applicable_sources",
        )

    def test_parse_failure(self):
        self.write("broken.py", "def broken(")
        report = self.report()
        self.assertEqual(report["coverage"]["status"], "error")
        self.assertEqual(len(report["errors"]), 1)

    def test_resource_limit_failure(self):
        path = self.write("large.py", "#" * 100)
        report = json.loads(render_json(
            scan_path(path, max_source_bytes=10)
        ))
        self.assertEqual(report["coverage"]["status"], "error")
        self.assertEqual(len(report["errors"]), 1)

    def test_missing_path(self):
        report = self.report(self.root / "missing")
        self.assertEqual(report["coverage"]["status"], "error")

    def test_legacy_discovery_preserved(self):
        python = self.write("app.py")
        self.write("index.html", "<button></button>")
        self.assertEqual(
            list(discover_sources(self.root)), [python]
        )
        report = self.report()
        self.assertEqual(report["files_discovered"], 1)
        self.assertEqual(report["files_analyzed"], 1)

    def test_excluded_directories(self):
        self.write("app.py")
        self.write("node_modules/index.html", "<button>")
        self.write(".venv/dependency.js", "const x = 1;")
        self.assertEqual(
            self.coverage()["status"], "complete"
        )

    @unittest.skipUnless(shutil.which("git"), "Git unavailable")
    def test_git_ignored_sources(self):
        subprocess.run(
            ["git", "init", "-q", str(self.root)],
            check=True, capture_output=True,
        )
        self.write(".gitignore", "generated/\n")
        self.write("app.py")
        self.write("generated/index.html", "<button>")
        coverage = self.coverage()
        self.assertEqual(coverage["status"], "complete")
        self.assertEqual(coverage["candidate_files"], 1)

    def test_symbolic_link_not_counted(self):
        self.write("app.py")
        target = self.write("index.html", "<button>Play</button>")
        try:
            (self.root / "linked.html").symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("Symbolic links unavailable")
        coverage = self.coverage()
        self.assertEqual(coverage["candidate_files"], 2)
        self.assertEqual(coverage["unsupported_files"], 0)
        self.assertEqual(coverage["analyzed_files"], 2)

    def test_filter_preserves_coverage(self):
        self.write(
            "app.py",
            "import gradio as gr\n"
            "gr.Button('!', elem_id='play')\n",
        )
        self.write("style.css", "button { color: red; }")
        original = scan_path(self.root)
        filtered = filter_result(original, confidence="low")
        before = json.loads(render_json(original))
        after = json.loads(render_json(filtered))
        self.assertEqual(before["coverage"], after["coverage"])
        self.assertEqual(len(before["findings"]), 1)
        self.assertEqual(len(after["findings"]), 0)

    def test_text_discloses_partial_coverage(self):
        self.write("app.py")
        self.write("style.css", "button { color: red; }")
        report = render_text(scan_path(self.root))
        self.assertIn("Coverage status: partial", report)

    def test_markdown_discloses_partial_coverage(self):
        self.write("app.py")
        self.write("style.css", "button { color: red; }")
        report = render_markdown(scan_path(self.root))
        self.assertIn("Coverage status: partial", report)

    def test_sarif_discloses_partial_coverage(self):
        self.write("app.py")
        self.write("style.css", "button { color: red; }")
        report = json.loads(
            render_sarif(scan_path(self.root), self.root)
        )
        run = report["runs"][0]
        self.assertEqual(
            run["properties"]["coverage"]["status"], "partial"
        )
        self.assertTrue(
            run["invocations"][0]["executionSuccessful"]
        )

    def test_cli_unsupported_exit(self):
        path = self.write("style.css", "button { color: red; }")
        result = self.cli(path, "--format", "json")
        self.assertEqual(result.returncode, 3)

    def test_cli_empty_exit(self):
        self.assertEqual(self.cli(self.root).returncode, 3)

    def test_cli_partial_default_exit(self):
        self.write("app.py")
        self.write("style.css", "button { color: red; }")
        self.assertEqual(self.cli(self.root).returncode, 0)

    def test_cli_partial_strict_exit(self):
        self.write("app.py")
        self.write("style.css", "button { color: red; }")
        result = self.cli(self.root, "--strict-coverage")
        self.assertEqual(result.returncode, 3)

    def test_cli_complete_strict_exit(self):
        self.write("app.py")
        result = self.cli(self.root, "--strict-coverage")
        self.assertEqual(result.returncode, 0)

    def test_cli_partial_findings_exit(self):
        self.write(
            "app.py",
            "import gradio as gr\n"
            "gr.Button('!', elem_id='play')\n",
        )
        self.write("style.css", "button { color: red; }")
        self.assertEqual(self.cli(self.root).returncode, 1)
        result = self.cli(self.root, "--strict-coverage")
        self.assertEqual(result.returncode, 3)

    def test_cli_error_precedence(self):
        self.write("broken.py", "def broken(")
        self.write("style.css", "button { color: red; }")
        result = self.cli(self.root, "--strict-coverage")
        self.assertEqual(result.returncode, 2)
        self.assertIn("Scan error", result.stdout)


if __name__ == "__main__":
    unittest.main()
