"""Tests for source-file resource protection."""

import tempfile
import unittest
from pathlib import Path

from cbput.scanner import scan_path


class ResourceLimitTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def write(self, name, content):
        path = self.root / name
        path.write_text(content, encoding="utf-8")
        return path

    def test_file_below_limit(self):
        path = self.write("app.py", "pass")
        result = scan_path(path, max_source_bytes=100)

        self.assertEqual(result.files_analyzed, 1)
        self.assertEqual(result.errors, [])

    def test_file_at_limit(self):
        path = self.write("app.py", "pass")
        result = scan_path(path, max_source_bytes=4)

        self.assertEqual(result.files_analyzed, 1)
        self.assertEqual(result.errors, [])

    def test_file_above_limit(self):
        path = self.write("app.py", "pass")
        result = scan_path(path, max_source_bytes=3)

        self.assertEqual(result.files_discovered, 1)
        self.assertEqual(result.files_analyzed, 0)
        self.assertEqual(len(result.errors), 1)
        self.assertIn(
            "exceeds size limit",
            result.errors[0].message,
        )

    def test_continue_after_oversized_file(self):
        self.write("large.py", "#" * 100)
        self.write("small.py", "pass")

        result = scan_path(
            self.root, max_source_bytes=50
        )

        self.assertEqual(result.files_discovered, 2)
        self.assertEqual(result.files_analyzed, 1)
        self.assertEqual(len(result.errors), 1)

    def test_invalid_limit(self):
        with self.assertRaises(ValueError):
            scan_path(self.root, max_source_bytes=0)

        with self.assertRaises(ValueError):
            scan_path(self.root, max_source_bytes=-1)

    def test_limit_measured_in_bytes(self):
        path = self.write("app.py", "#é")

        result = scan_path(
            path, max_source_bytes=2
        )

        self.assertEqual(result.files_analyzed, 0)
        self.assertEqual(len(result.errors), 1)

    def test_oversized_invalid_source_not_parsed(self):
        path = self.write(
            "broken.py", "def broken(" * 20
        )

        result = scan_path(
            path, max_source_bytes=10
        )

        self.assertEqual(len(result.errors), 1)
        self.assertIn(
            "exceeds size limit",
            result.errors[0].message,
        )


if __name__ == "__main__":
    unittest.main()
