"""Regression tests for remediation proposal models."""

import unittest
from dataclasses import replace
from hashlib import sha256

from cbput.models import Finding
from cbput.remediation import SourceEdit, RemediationProposal


class RemediationTests(unittest.TestCase):
    def setUp(self):
        self.finding = Finding("CBPUT-GR001", "app.py", 2, 1, "warning", "high", "Unnamed button", "Unclear action", "Provide a name")
        self.edit = SourceEdit("app.py", 0, 1, b"!", b"Save", sha256(b"!").hexdigest())
        self.proposal = RemediationProposal(self.finding, "replace_label", "high", "patch_candidate", "Known action", "Save", edits=(self.edit,), verification=("Run tests", "Verify with screen reader"))

    def test_valid_edit(self):
        self.assertEqual(self.edit.replacement, b"Save")

    def test_invalid_range(self):
        with self.assertRaises(ValueError):
            replace(self.edit, start=-1)

    def test_range_mismatch(self):
        with self.assertRaises(ValueError):
            replace(self.edit, end=2)

    def test_invalid_fingerprint(self):
        with self.assertRaises(ValueError):
            replace(self.edit, source_sha256="invalid")

    def test_noop_edit(self):
        with self.assertRaises(ValueError):
            replace(self.edit, replacement=b"!")

    def test_valid_candidate(self):
        self.assertEqual(self.proposal.disposition, "patch_candidate")

    def test_candidate_requires_edits(self):
        with self.assertRaises(ValueError):
            replace(self.proposal, edits=())

    def test_candidate_requires_verification(self):
        with self.assertRaises(ValueError):
            replace(self.proposal, verification=())

    def test_independent_confidence(self):
        with self.assertRaises(ValueError):
            replace(self.proposal, confidence="low")

    def test_manual_review(self):
        proposal = replace(self.proposal, disposition="manual_review", confidence="low", edits=())
        self.assertEqual(proposal.finding.confidence, "high")
        self.assertEqual(proposal.confidence, "low")

    def test_manual_review_rejects_edits(self):
        with self.assertRaises(ValueError):
            replace(self.proposal, disposition="manual_review")

    def test_evidence_detected_rejects_candidate(self):
        with self.assertRaises(ValueError):
            replace(self.proposal, finding=replace(self.finding, remediation_status="evidence_detected"))
