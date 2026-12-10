"""Regression tests for safe in-memory source editing."""

import unittest
from dataclasses import replace
from hashlib import sha256

from cbput.remediation import SourceEdit
from cbput.source_edits import SourceEditError, preview_edits


class SourceEditTests(unittest.TestCase):
    def setUp(self):
        self.source = b"abcdef"
        self.digest = sha256(self.source).hexdigest()

    def edit(self, start, end, replacement):
        return SourceEdit("app.py", start, end, self.source[start:end], replacement, self.digest)

    def preview(self, *edits):
        return preview_edits(self.source, edits, file="app.py")

    def test_single_replacement(self):
        self.assertEqual(self.preview(self.edit(1, 3, b"XYZ")), b"aXYZdef")

    def test_multiple_replacements(self):
        self.assertEqual(self.preview(self.edit(4, 6, b"Z"), self.edit(0, 1, b"XY")), b"XYbcdZ")

    def test_empty_edits(self):
        self.assertEqual(self.preview(), self.source)

    def test_insertion(self):
        self.assertEqual(self.preview(self.edit(3, 3, b"!")), b"abc!def")

    def test_deletion(self):
        self.assertEqual(self.preview(self.edit(1, 3, b"")), b"adef")

    def test_adjacent_edits(self):
        self.assertEqual(self.preview(self.edit(0, 2, b"X"), self.edit(2, 4, b"Y")), b"XYef")

    def test_stale_source(self):
        with self.assertRaises(SourceEditError):
            preview_edits(b"changed", (self.edit(0, 1, b"X"),), file="app.py")

    def test_wrong_original(self):
        with self.assertRaises(SourceEditError):
            self.preview(replace(self.edit(0, 1, b"X"), original=b"Z"))

    def test_wrong_file(self):
        with self.assertRaises(SourceEditError):
            self.preview(replace(self.edit(0, 1, b"X"), file="other.py"))

    def test_out_of_bounds(self):
        with self.assertRaises(SourceEditError):
            self.preview(SourceEdit("app.py", 6, 7, b"x", b"y", self.digest))

    def test_overlap(self):
        with self.assertRaises(SourceEditError):
            self.preview(self.edit(0, 3, b"X"), self.edit(2, 4, b"Y"))

    def test_duplicate_insertions(self):
        with self.assertRaises(SourceEditError):
            self.preview(self.edit(2, 2, b"X"), self.edit(2, 2, b"Y"))

    def test_insertion_inside_replacement(self):
        with self.assertRaises(SourceEditError):
            self.preview(self.edit(0, 4, b"X"), self.edit(2, 2, b"Y"))

    def test_same_start_conflict(self):
        with self.assertRaises(SourceEditError):
            self.preview(self.edit(0, 0, b"X"), self.edit(0, 1, b"Y"))

    def test_unicode_and_line_endings(self):
        source = "# caf\u00e9\r\n!\r\n".encode("utf-8")
        start = source.index(b"!")
        edit = SourceEdit("app.py", start, start + 1, b"!", b"Save", sha256(source).hexdigest())
        self.assertEqual(preview_edits(source, (edit,), file="app.py"), source.replace(b"!", b"Save"))

    def test_end_insertion(self):
        self.assertEqual(self.preview(self.edit(6, 6, b"!")), b"abcdef!")
