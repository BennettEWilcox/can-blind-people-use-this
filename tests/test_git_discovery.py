"""Tests for Git-aware source discovery."""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from cbput.scanner import discover_sources, scan_path


@unittest.skipUnless(shutil.which("git"), "Git unavailable")
class GitDiscoveryTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

        self.git("init", "-q")

    def tearDown(self):
        self.temp.cleanup()

    def git(self, *args):
        subprocess.run(
            ["git", "-C", str(self.root), *args],
            check=True,
            capture_output=True,
        )

    def write(self, name, content="pass"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def discovered(self, root=None):
        return {
            path.relative_to(self.root).as_posix()
            for path in discover_sources(
                root or self.root
            )
        }

    def test_tracked_source(self):
        self.write("app.py")
        self.git("add", "app.py")
        self.assertEqual(
            self.discovered(), {"app.py"}
        )

    def test_untracked_source(self):
        self.write("new.py")
        self.assertEqual(
            self.discovered(), {"new.py"}
        )

    def test_ignored_dependency_cache(self):
        self.write(".gitignore", "run/\n")
        self.write("app.py")
        self.write("run/cache/dependency.py")
        self.assertEqual(
            self.discovered(), {"app.py"}
        )

    def test_nested_gitignore(self):
        self.write("lib/.gitignore", "generated/\n")
        self.write("lib/app.py")
        self.write("lib/generated/output.py")
        self.assertEqual(
            self.discovered(), {"lib/app.py"}
        )

    def test_tracked_ignored_file(self):
        self.write("app.py")
        self.git("add", "app.py")
        self.write(".gitignore", "app.py\n")
        self.assertEqual(
            self.discovered(), {"app.py"}
        )

    def test_deleted_tracked_file(self):
        path = self.write("app.py")
        self.git("add", "app.py")
        path.unlink()
        self.assertEqual(
            self.discovered(), set()
        )

    def test_no_duplicate_paths(self):
        self.write("app.py")
        self.git("add", "app.py")
        self.write("app.py", "print('changed')")
        self.assertEqual(
            len(list(discover_sources(self.root))), 1
        )

    def test_subdirectory_scan(self):
        self.write("lib/app.py")
        self.write("other/app.py")
        self.assertEqual(
            self.discovered(self.root / "lib"),
            {"lib/app.py"},
        )

    def test_excluded_dependency_directory(self):
        self.write("app.py")
        self.write("python_env/dependency.py")
        self.write("e2a_pip_cache/dependency.py")
        self.assertEqual(
            self.discovered(), {"app.py"}
        )

    def test_explicit_ignored_file(self):
        self.write(".gitignore", "ignored.py\n")
        path = self.write("ignored.py")
        self.assertEqual(
            scan_path(path).files_analyzed, 1
        )

    def test_symbolic_link(self):
        target = self.write("app.py")
        (self.root / "linked.py").symlink_to(target)
        self.assertEqual(
            self.discovered(), {"app.py"}
        )

    def test_filename_with_spaces(self):
        self.write("my application.py")
        self.assertEqual(
            self.discovered(), {"my application.py"}
        )

    def test_scan_ignores_invalid_dependency(self):
        self.write(".gitignore", "run/\n")
        self.write("app.py")
        self.write("run/broken.py", "def broken(")

        result = scan_path(self.root)

        self.assertEqual(result.files_discovered, 1)
        self.assertEqual(result.files_analyzed, 1)
        self.assertEqual(result.errors, [])


if __name__ == "__main__":
    unittest.main()
