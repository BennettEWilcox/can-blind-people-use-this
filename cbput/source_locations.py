"""Conservative source-byte boundaries for Python syntax nodes."""
import ast
import io
import tokenize
from cbput.source_edits import SourceEditError

def node_byte_range(source: bytes, node: ast.AST) -> tuple[int, int]:
    """Resolve AST coordinates against supported UTF-8 source."""
    encoding = tokenize.detect_encoding(io.BytesIO(source).readline)[0]
    if encoding != "utf-8":
        raise SourceEditError("Only UTF-8 source without BOM is supported.")
    source.decode("utf-8")
    if b"\r" in source.replace(b"\r\n", b""):
        raise SourceEditError("Unsupported source line endings.")
    lines = source.split(b"\n")
    coordinates = (getattr(node, "lineno", None), getattr(node, "col_offset", None), getattr(node, "end_lineno", None), getattr(node, "end_col_offset", None))
    if any(type(value) is not int for value in coordinates):
        raise SourceEditError("Complete AST source coordinates are required.")
    first, column, last, end_column = coordinates
    if not 1 <= first <= last <= len(lines):
        raise SourceEditError("Invalid source line range.")
    if not 0 <= column <= len(lines[first - 1].removesuffix(b"\r")) or not 0 <= end_column <= len(lines[last - 1].removesuffix(b"\r")):
        raise SourceEditError("Invalid source column range.")
    start = sum(len(line) + 1 for line in lines[:first - 1]) + column
    end = sum(len(line) + 1 for line in lines[:last - 1]) + end_column
    if not 0 <= start < end <= len(source):
        raise SourceEditError("Invalid source byte range.")
    source[:start].decode("utf-8")
    source[start:end].decode("utf-8")
    return start, end
