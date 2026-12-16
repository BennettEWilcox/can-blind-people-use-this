"""Qualification of language-independent analyzer dispatch."""

import json
import tempfile
import unittest
from dataclasses import FrozenInstanceError, replace
from pathlib import Path

from cbput.scanner import (
    discover_sources,
    scan_path,
    source_language,
)
from cbput.reporters.filters import filter_result
from cbput.reporters.json import render_json
from cbput.reporters.text import render_text
from cbput.reporters.markdown import render_markdown
from cbput.reporters.sarif import render_sarif


class DispatchTests(unittest.TestCase):

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def write(self, name, content="pass"):
        path = self.root / name
        path.write_text(content, encoding="utf-8")
        return path

    def registry(self):
        from cbput.analyzers.registry import (
            DEFAULT_REGISTRY,
        )
        return DEFAULT_REGISTRY

    def synthetic_registry(self, events):
        from cbput.analyzers.registry import (
            AnalyzerSpec,
            DEFAULT_REGISTRY,
        )

        def parse(path):
            events.append(("parse", path.name))
            return path.read_text(encoding="utf-8")

        def prepare(root, trees):
            events.append(("prepare", len(trees)))
            return frozenset(trees)

        def analyze(tree, path, context):
            events.append(("analyze", path.name))
            if path not in context:
                raise AssertionError("Missing project context")
            return []

        analyzer = AnalyzerSpec(
            parse=parse,
            prepare=prepare,
            analyze=analyze,
            rule_ids=("CBPUT-TEST001",),
            limitations=("Synthetic analyzer only.",),
        )

        registry = dict(DEFAULT_REGISTRY)
        registry["html"] = replace(
            registry["html"],
            analyzer=analyzer,
        )
        return registry

    def test_recognition_preserved(self):
        cases = {
            "a.py": "python",
            "a.PY": "python",
            "a.html": "html",
            "a.htm": "html",
            "a.js": "javascript",
            "a.mjs": "javascript",
            "a.jsx": "jsx",
            "a.ts": "typescript",
            "a.tsx": "tsx",
            "a.css": "css",
            "a.txt": "unknown",
        }
        for name, expected in cases.items():
            with self.subTest(name=name):
                self.assertEqual(
                    source_language(Path(name)),
                    expected,
                )

    def test_registry_immutable(self):
        registry = self.registry()
        with self.assertRaises(TypeError):
            registry["python"] = None

    def test_capability_immutable(self):
        capability = self.registry()["python"]
        with self.assertRaises(FrozenInstanceError):
            capability.analyzer = None

    def test_python_available(self):
        self.assertIsNotNone(
            self.registry()["python"].analyzer
        )

    def test_html_available(self):
        self.assertIsNotNone(
            self.registry()["html"].analyzer
        )
        self.assertIsNone(
            self.registry()["css"].analyzer
        )

    def test_uppercase_python_remains_unsupported(self):
        path = self.write("app.PY")
        result = scan_path(path)
        self.assertEqual(
            result.coverage.status, "unsupported"
        )
        self.assertEqual(result.files_discovered, 0)

    def test_legacy_discovery_remains_python_only(self):
        python = self.write("app.py")
        self.write("index.html", "<button>")
        self.assertEqual(
            list(discover_sources(self.root)),
            [python],
        )

    def test_successful_python_rule_metadata(self):
        result = scan_path(self.write("app.py"))
        report = json.loads(render_json(result))
        self.assertEqual(
            report["active_rules"], ["CBPUT-GR001"]
        )

    def test_failed_parse_has_no_active_rules(self):
        result = scan_path(
            self.write("broken.py", "def broken(")
        )
        report = json.loads(render_json(result))
        self.assertEqual(report["active_rules"], [])

    def test_unsupported_has_no_active_rules(self):
        result = scan_path(
            self.write("style.css", "button { color: red; }")
        )
        report = json.loads(render_json(result))
        self.assertEqual(report["active_rules"], [])

    def test_second_analyzer_dispatch(self):
        events = []
        registry = self.synthetic_registry(events)
        self.write("app.py")
        self.write("index.html", "<button>")
        self.write("other.htm", "<button>")

        result = scan_path(
            self.root, registry=registry
        )

        self.assertEqual(result.coverage.status, "complete")
        self.assertEqual(result.coverage.candidate_files, 3)
        self.assertEqual(result.coverage.analyzed_files, 3)
        self.assertEqual(result.coverage.failed_files, 0)

        # Legacy counters remain Python-specific.
        self.assertEqual(result.files_discovered, 1)
        self.assertEqual(result.files_analyzed, 1)

        self.assertEqual(
            result.coverage.languages["html"]["analyzed_files"],
            2,
        )

        self.assertEqual(events, [
            ("parse", "index.html"),
            ("parse", "other.htm"),
            ("prepare", 2),
            ("analyze", "index.html"),
            ("analyze", "other.htm"),
        ])

        report = json.loads(render_json(result))
        self.assertEqual(
            report["active_rules"],
            ["CBPUT-GR001", "CBPUT-TEST001"],
        )

    def test_synthetic_analyzer_not_persistent(self):
        events = []
        registry = self.synthetic_registry(events)
        path = self.write("index.html", "<button>Play</button>")

        result = scan_path(path, registry=registry)
        self.assertEqual(result.coverage.status, "complete")

        default = scan_path(path)
        self.assertEqual(default.coverage.status, "complete")
        self.assertEqual(default.active_rules, [
            "CBPUT-HTML001", "CBPUT-HTML002", "CBPUT-HTML003"
        ])
        self.assertEqual(default.findings, [])
        self.assertEqual(default.observations, [])
        self.assertEqual(len(events), 3)

    def test_context_failure_is_accounted_for(self):
        events = []
        registry = self.synthetic_registry(events)

        def fail(root, trees):
            raise OSError("Synthetic context failure")

        capability = registry["html"]
        registry["html"] = replace(
            capability,
            analyzer=replace(
                capability.analyzer, prepare=fail
            ),
        )

        self.write("app.py")
        self.write("index.html", "<button>")
        self.write("other.htm", "<button>")

        result = scan_path(
            self.root, registry=registry
        )

        self.assertEqual(result.coverage.status, "error")
        self.assertEqual(result.coverage.analyzed_files, 1)
        self.assertEqual(result.coverage.failed_files, 2)
        self.assertEqual(
            result.coverage.languages["html"]["failed_files"],
            2,
        )
        self.assertEqual(
            json.loads(render_json(result))["active_rules"],
            ["CBPUT-GR001"],
        )

    def test_metadata_survives_filtering(self):
        events = []
        registry = self.synthetic_registry(events)
        path = self.write("index.html", "<button>")

        result = scan_path(path, registry=registry)
        filtered = filter_result(result, confidence="low")

        before = json.loads(render_json(result))
        after = json.loads(render_json(filtered))

        self.assertEqual(
            before["active_rules"], after["active_rules"]
        )
        self.assertEqual(
            before["coverage_limitations"],
            after["coverage_limitations"],
        )

    def test_reporters_use_analyzer_metadata(self):
        events = []
        registry = self.synthetic_registry(events)
        path = self.write("index.html", "<button>")
        result = scan_path(path, registry=registry)

        for report in (
            render_text(result),
            render_markdown(result),
        ):
            self.assertIn("Synthetic analyzer only", report)
            self.assertNotIn("Gradio button labels", report)

        report = json.loads(render_json(result))
        self.assertIn(
            "Synthetic analyzer only.",
            report["coverage_limitations"],
        )

        sarif = json.loads(
            render_sarif(result, path)
        )["runs"][0]

        self.assertIn(
            "Synthetic analyzer only.",
            sarif["properties"]["coverageLimitations"],
        )


if __name__ == "__main__":
    unittest.main()
