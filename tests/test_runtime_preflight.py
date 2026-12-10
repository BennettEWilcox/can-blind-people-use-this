from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from benchmarks.runtime_preflight import AFTER_REVISION, inspect_runtime


class RuntimePreflightTests(unittest.TestCase):
    def test_matching_revision_is_not_runtime_validation(self):
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            source = root / "lib" / "gradio.py"
            source.parent.mkdir()
            source.write_bytes(b"source snapshot")
            for name in ("playwright", "axe-core"):
                package = root / "node_modules" / name / "package.json"
                package.parent.mkdir(parents=True)
                package.write_text(f'{{"name":"{name}","version":"1.2.3"}}', encoding="utf-8")
            responses = [str(root).encode() + b"\n", AFTER_REVISION.encode() + b"\n", b"", b""]
            checksum = sha256(source.read_bytes()).hexdigest()
            with patch("benchmarks.runtime_preflight._git", side_effect=responses), patch.dict(
                "benchmarks.runtime_preflight.EXPECTED", {"after": {"sha256": checksum}}
            ):
                result = inspect_runtime(root, toolchain=root)
        self.assertTrue(result["source_matches"])
        self.assertEqual(result["blockers"], [])
        self.assertEqual(result["runtime_checks"], "not run")
        self.assertEqual(result["runtime_isolation"], "unverified")
        self.assertEqual(result["manual_screen_reader"], "pending")

    def test_dirty_checkout_and_missing_tools_remain_blockers(self):
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            source = root / "lib" / "gradio.py"
            source.parent.mkdir()
            source.write_bytes(b"different snapshot")
            responses = [str(root).encode(), b"unexpected", b" M lib/gradio.py\0", b"data\0"]
            with patch("benchmarks.runtime_preflight._git", side_effect=responses):
                report = inspect_runtime(root)
        self.assertFalse(report["source_matches"])
        self.assertTrue(report["tracked_changes"])
        self.assertEqual(report["untracked_file_count"], 1)
        self.assertEqual(len(report["blockers"]), 6)
