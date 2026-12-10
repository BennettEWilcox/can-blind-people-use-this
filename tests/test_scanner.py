"""Tests for safe source discovery and analysis."""

import tempfile
import unittest
from pathlib import Path

from cbput.scanner import scan_path
from cbput.reporters.json import render_json
from cbput.reporters.text import render_text


class ScannerTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def test_valid_python(self):
        self.write("app.py", "print('hello')")
        result = scan_path(self.root)
        self.assertEqual(result.files_analyzed, 1)
        self.assertEqual(result.errors, [])

    def test_source_is_not_executed(self):
        marker = self.root / "executed.txt"
        self.write(
            "danger.py",
            f"open({str(marker)!r}, 'w').write('executed')",
        )
        result = scan_path(self.root)
        self.assertEqual(result.files_analyzed, 1)
        self.assertFalse(marker.exists())

    def test_invalid_python(self):
        self.write("broken.py", "def broken(")
        result = scan_path(self.root)
        self.assertEqual(result.files_discovered, 1)
        self.assertEqual(result.files_analyzed, 0)
        self.assertEqual(len(result.errors), 1)

    def test_excluded_directories(self):
        self.write("app.py", "pass")
        self.write(".venv/dependency.py", "pass")
        self.write(".git/ignored.py", "pass")
        self.write("node_modules/ignored.py", "pass")
        result = scan_path(self.root)
        self.assertEqual(result.files_analyzed, 1)

    def test_single_file(self):
        path = self.write("app.py", "pass")
        result = scan_path(path)
        self.assertEqual(result.files_analyzed, 1)

    def test_missing_path(self):
        result = scan_path(self.root / "missing")
        self.assertEqual(len(result.errors), 1)

    def test_symbolic_link(self):
        target = self.write("app.py", "pass")
        (self.root / "linked.py").symlink_to(target)
        result = scan_path(self.root)
        self.assertEqual(result.files_analyzed, 1)

    def test_non_python_files(self):
        self.write("notes.txt", "not Python")
        result = scan_path(self.root)
        self.assertEqual(result.files_discovered, 0)

    def test_text_report(self):
        self.write("app.py", "pass")
        report = render_text(scan_path(self.root))
        self.assertIn("Files analyzed: 1", report)

    def test_json_report(self):
        import json
        self.write("app.py", "pass")
        report = json.loads(
            render_json(scan_path(self.root))
        )
        self.assertEqual(report["files_analyzed"], 1)
        self.assertFalse(report["rules_implemented"])


if __name__ == "__main__":
    unittest.main()
