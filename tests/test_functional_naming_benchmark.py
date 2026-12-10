from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from benchmarks.functional_naming import run_competitive_cases, run_frozen


class FunctionalNamingBenchmarkTests(unittest.TestCase):
    def test_versioned_cases_reproduce_naming_and_abstention_outcomes(self):
        report = run_competitive_cases()
        self.assertEqual(len(report), 15)
        self.assertEqual(report["adequate readable source control"]["findings"], 0)
        decision, = report["indirect callback"]["decisions"]
        self.assertEqual((decision["disposition"], decision["name"]), ("abstain", None))
        self.assertEqual(report["unknown playback state"]["adequacy"]["status"], "indeterminate")

    def test_before_and_after_regression_requires_review_not_automatic_change(self):
        report = run_competitive_cases()
        before, = report["before behavior regression"]["decisions"]
        after, = report["after behavior regression"]["decisions"]
        self.assertEqual((before["adequacy"]["status"], after["adequacy"]["status"]),
                         ("adequate", "misleading"))
        self.assertEqual((after["disposition"], after["name"]), ("review", None))

    def test_frozen_benchmark_rejects_changed_snapshot(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "after"
            path.mkdir()
            (path / "gradio.py").write_text("# different revision\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                run_frozen(Path(temp))
