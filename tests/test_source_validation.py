"""Regression tests for project source validation."""

import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

from cbput.remediation import SourceEdit
from cbput.source_edits import SourceEditError
from cbput.source_validation import preview_project_file, resolve_source, validate_python


class SourceValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = b"x = 1\n"
        self.path = self.root / "app.py"
        self.path.write_bytes(self.source)
        self.edit = SourceEdit("app.py", 4, 5, b"1", b"2", sha256(self.source).hexdigest())

    def test_valid_preview(self):
        self.assertEqual(preview_project_file(self.root, "app.py", (self.edit,)), b"x = 2\n")
        self.assertEqual(self.path.read_bytes(), self.source)

    def test_absolute_path(self):
        with self.assertRaises(SourceEditError):
            resolve_source(self.root, str(self.path))

    def test_parent_traversal(self):
        with self.assertRaises(SourceEditError):
            resolve_source(self.root, "../app.py")

    def test_windows_drive(self):
        with self.assertRaises(SourceEditError):
            resolve_source(self.root, "C:/app.py")

    def test_windows_traversal(self):
        with self.assertRaises(SourceEditError):
            resolve_source(self.root, ".." + chr(92) + "app.py")

    def test_missing_file(self):
        with self.assertRaises(SourceEditError):
            resolve_source(self.root, "missing.py")

    def test_unsupported_extension(self):
        with self.assertRaises(SourceEditError):
            resolve_source(self.root, "app.txt")

    def test_nested_source(self):
        nested = self.root / "lib"
        nested.mkdir()
        target = nested / "app.py"
        target.write_bytes(self.source)
        self.assertEqual(resolve_source(self.root, "lib/app.py"), target.resolve())

    def test_symlink(self):
        link = self.root / "link.py"
        try:
            link.symlink_to(self.path)
        except (OSError, NotImplementedError):
            self.skipTest("Symbolic links unavailable")
        with self.assertRaises(SourceEditError):
            resolve_source(self.root, "link.py")

    def test_symlink_directory(self):
        directory = self.root / "lib"
        directory.mkdir()
        (directory / "app.py").write_bytes(self.source)
        link = self.root / "alias"
        try:
            link.symlink_to(directory, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("Symbolic links unavailable")
        with self.assertRaises(SourceEditError):
            resolve_source(self.root, "alias/app.py")

    def test_size_limit(self):
        with self.assertRaises(SourceEditError):
            preview_project_file(self.root, "app.py", (self.edit,), max_source_bytes=2)

    def test_corrected_size_limit(self):
        edit = SourceEdit("app.py", 4, 5, b"1", b"123456789", sha256(self.source).hexdigest())
        with self.assertRaises(SourceEditError):
            preview_project_file(self.root, "app.py", (edit,), max_source_bytes=8)

    def test_invalid_limit(self):
        with self.assertRaises(SourceEditError):
            preview_project_file(self.root, "app.py", (), max_source_bytes=0)

    def test_invalid_syntax(self):
        with self.assertRaises(SourceEditError):
            validate_python(self.source, b"x = (\n", "app.py")

    def test_invalid_compile_context(self):
        with self.assertRaises(SourceEditError):
            validate_python(self.source, b"return 1\n", "app.py")

    def test_invalid_encoding(self):
        with self.assertRaises(SourceEditError):
            validate_python(self.source, bytes([255]), "app.py")

    def test_encoding_change(self):
        with self.assertRaises(SourceEditError):
            validate_python(self.source, b"# coding: latin-1\nx = 2\n", "app.py")

    def test_non_utf8_preservation(self):
        source = b"# coding: latin-1\n# caf" + bytes([233]) + b"\nx = 1\n"
        validate_python(source, source.replace(b"x = 1", b"x = 2"), "app.py")

    def test_source_not_executed(self):
        validate_python(self.source, b"raise RuntimeError()\n", "app.py")
