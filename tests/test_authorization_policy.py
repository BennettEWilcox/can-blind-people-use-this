"""Regression checks for the published local batch authorization policy."""

from pathlib import Path
import unittest


class AuthorizationPolicyTests(unittest.TestCase):
    def test_batch_authorization_preserves_validation_and_external_boundaries(self):
        instructions = (Path(__file__).resolve().parents[1] / "AGENTS.md").read_text(encoding="utf-8")
        policy = instructions.split("## Authorization and preservation", 1)[1]
        policy = policy.split("## Engineering and validation", 1)[0]
        for safeguard in (
            "explicitly approved local commit batch",
            "within the stated scope",
            "distinct commits",
            "full strict suite and both frozen ebook2audiobook benchmarks",
            "Batch authorization applies only to local commits",
            "External correspondence requires separate explicit authorization",
            "pushes, releases, and upstream contributions",
        ):
            with self.subTest(safeguard=safeguard):
                self.assertIn(safeguard, policy)
