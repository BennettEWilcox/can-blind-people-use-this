"""Check metadata, licenses and source test inputs in an explicit sdist/wheel pair."""

import argparse
import ast
from email import policy
from email.parser import BytesParser
from hashlib import sha256
from pathlib import Path, PurePosixPath
import tarfile
import tomllib
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[1]
LICENSE_FILES = ("LICENSE", "LICENSES/MIT-legacy.txt", "THIRD_PARTY_NOTICES.md")
LEGACY_MIT_SHA256 = "90c766984517a0071f6fc9eb2c9cd5b15f4b89b43902eadcbb478459717eaa05"
SOURCE_TEST_INPUTS = (
    "tests/dialog_template_fixture.txt",
    "tests/modal_proxy_source_fixture.txt",
    "tests/nested_dialog_state_fixture.txt",
    "AGENTS.md",
    "benchmarks/web_foundation/README.md",
    "benchmarks/web_foundation/specification.json",
    "benchmarks/web_foundation/fixtures.json",
    "benchmarks/web_foundation/verify.py",
)
DEPENDENCIES = {
    "tree-sitter-html==0.23.2",
    "tree-sitter-javascript==0.25.0",
    "tree-sitter==0.27.0",
}


def project_metadata():
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]


def verify_distributions(sdist, wheel):
    """Read only named archive members. Do not extract or execute either archive."""
    project = project_metadata()
    version = project["version"]
    archive_root = f"cbput-{version}"
    dist_info = f"{archive_root}.dist-info"

    with tarfile.open(sdist, "r:gz") as source, zipfile.ZipFile(wheel) as binary:
        source_names = [item.name for item in source.getmembers()]
        wheel_names = binary.namelist()
        for names in (source_names, wheel_names):
            if len(set(names)) != len(names):
                raise ValueError("Distribution includes duplicate archive paths.")
            for name in names:
                parts = PurePosixPath(name).parts
                if (name.startswith("/") or "\\" in name or ".." in parts
                        or ".git" in parts or "node_modules" in parts
                        or PurePosixPath(name).suffix in {".dmg", ".flac", ".wav", ".so", ".dll", ".dylib"}):
                    raise ValueError(f"Unexpected distribution path: {name}")

        def read_source(name):
            item = source.getmember(name)
            if not item.isfile():
                raise ValueError(f"Expected a regular archive member: {name}")
            with source.extractfile(item) as contents:
                return contents.read()

        for raw in (
            read_source(f"{archive_root}/PKG-INFO"),
            binary.read(f"{dist_info}/METADATA"),
        ):
            metadata = BytesParser(policy=policy.default).parsebytes(raw)
            if (metadata.get_all("Version") != [version]
                    or metadata.get_all("License-Expression") != ["AGPL-3.0-only"]
                    or set(metadata.get_all("License-File", [])) != set(LICENSE_FILES)
                    or set(metadata.get_all("Requires-Dist", [])) != DEPENDENCIES
                    or metadata.get("License") is not None):
                raise ValueError("Distribution metadata does not match the v0.2 licensing contract.")

        for path in LICENSE_FILES:
            expected = (ROOT / path).read_bytes()
            if (read_source(f"{archive_root}/{path}") != expected
                    or binary.read(f"{dist_info}/licenses/{path}") != expected):
                raise ValueError(f"Distribution notice differs from source: {path}")

        for path in SOURCE_TEST_INPUTS:
            member = f"{archive_root}/{path}"
            if member not in source_names:
                raise ValueError(f"Source distribution omits test input: {path}")
            if read_source(member) != (ROOT / path).read_bytes():
                raise ValueError(f"Source distribution test input differs from source: {path}")


class DistributionLicenseTests(unittest.TestCase):
    def test_license_metadata_and_package_version(self):
        project = project_metadata()
        self.assertEqual(project["license"], "AGPL-3.0-only")
        self.assertEqual(tuple(project["license-files"]), LICENSE_FILES)
        self.assertEqual(set(project["dependencies"]), DEPENDENCIES)
        tree = ast.parse((ROOT / "cbput/__init__.py").read_bytes())
        assignment, = [node for node in tree.body if isinstance(node, ast.Assign)
                       and any(isinstance(name, ast.Name) and name.id == "__version__" for name in node.targets)]
        self.assertEqual(ast.literal_eval(assignment.value), project["version"])

    def test_canonical_license_and_unchanged_historical_notice(self):
        license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertTrue(license_text.lstrip().startswith("GNU AFFERO GENERAL PUBLIC LICENSE"))
        self.assertIn("Version 3, 19 November 2007", license_text)
        self.assertIn("13. Remote Network Interaction", license_text)
        self.assertIn("END OF TERMS AND CONDITIONS", license_text)
        legacy = (ROOT / "LICENSES/MIT-legacy.txt").read_bytes()
        self.assertEqual(sha256(legacy).hexdigest(), LEGACY_MIT_SHA256)

    def test_public_commercial_notice_grants_no_rights(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(f"CBPUT Core v{project_metadata()['version']} is licensed under the", readme)
        notice, = [line for line in readme.splitlines() if "Alternative commercial licensing" in line]
        self.assertIn("Alternative commercial licensing for CBPUT Spatial is available subject to a separate written agreement.", notice)
        self.assertIn("This notice grants no additional rights.", notice)
        self.assertIn("does not waive obligations for use or distribution of Core", notice)
        self.assertIn("LICENSES/MIT-legacy.txt", readme)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdist", type=Path)
    parser.add_argument("wheel", type=Path)
    args = parser.parse_args()
    verify_distributions(args.sdist, args.wheel)
    print("Distribution licensing and source test inputs verified.")
