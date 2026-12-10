import ast
import unittest
from cbput.source_locations import node_byte_range
from cbput.source_edits import SourceEditError

class SourceLocationTests(unittest.TestCase):
    def extract(self, source):
        node = ast.parse(source).body[-1].value
        start, end = node_byte_range(source, node)
        return source[start:end]

    def test_ascii(self):
        self.assertEqual(self.extract(b"x = 123"), b"123")

    def test_unicode_label(self):
        self.assertEqual(self.extract("x = \"✓\"".encode()), "\"✓\"".encode())

    def test_unicode_prefix(self):
        self.assertEqual(self.extract("élément = \"✓\"".encode()), "\"✓\"".encode())

    def test_multiple_lines(self):
        self.assertEqual(self.extract(b"# comment\nx = 123\n"), b"123")

    def test_crlf(self):
        self.assertEqual(self.extract(b"# comment\r\nx = 123\r\n"), b"123")

    def test_multiline_expression(self):
        self.assertEqual(self.extract(b"x = [\n  1,\n  2\n]"), b"[\n  1,\n  2\n]")

    def test_utf8_declaration(self):
        self.assertEqual(self.extract(b"# coding: utf-8\nx = 123"), b"123")

    def test_bom_rejected(self):
        with self.assertRaises(SourceEditError):
            self.extract(bytes.fromhex("efbbbf") + b"x = 123")

    def test_other_encoding_rejected(self):
        with self.assertRaises(SourceEditError):
            self.extract(b"# coding: latin-1\nx = 123")

    def test_bare_carriage_return_rejected(self):
        with self.assertRaises(SourceEditError):
            self.extract(b"# comment\rx = 123")

    def test_missing_coordinates(self):
        with self.assertRaises(SourceEditError):
            node_byte_range(b"x = 123", ast.Constant(value=123))

    def test_invalid_column(self):
        node = ast.parse(b"x = 123").body[0].value
        node.end_col_offset = 999
        with self.assertRaises(SourceEditError):
            node_byte_range(b"x = 123", node)
