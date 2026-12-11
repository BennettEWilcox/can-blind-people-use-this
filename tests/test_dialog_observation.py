import ast
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import unittest

from cbput.analyzers.python import analyze_python
from cbput.dialog_observation import DialogObservation, corroborate_dialog_observation
from cbput.dialog_proxy_correction import VerifiedDialogForward, propose_dialog_button


class DialogObservationTests(unittest.TestCase):
    def setUp(self):
        fixture = Path(__file__).with_name("dialog_template_fixture.txt")
        self.source = fixture.read_bytes().replace(
            b'_actions("archive")', b'_actions(session["mode"])'
        )
        tree = ast.parse(self.source)
        self.finding = next(item for item in analyze_python(tree, Path("app.py"))
                            if item.element_id == "event_archive_dismiss")
        self.observed = DialogObservation(
            "test-run", sha256(self.source).hexdigest(), 22, "context", "session['mode']",
            "archive", "visible archive controls", "event_archive_dismiss", 14, True, True, 1, True,
        )

    def test_one_observed_value_corroborates_but_does_not_resolve_mutable_state(self):
        corroboration = corroborate_dialog_observation(self.source, self.finding, self.observed)
        self.assertIsNotNone(corroboration)
        self.assertEqual(corroboration.argument_provenance[-1].kind, "mutable read")
        self.assertEqual(corroboration.observation.run_id, "test-run")
        approved = VerifiedDialogForward(
            self.observed.source_sha256, "event_archive_dismiss", 9, 1, 1, 1, True, "archive",
        )
        self.assertIsNone(propose_dialog_button(
            self.source, self.finding, approved, approved_name="Cancel archive"
        ).edit)

    def test_conflicting_value_run_evidence_and_source_locations_are_rejected(self):
        for observation in (
            replace(self.observed, observed_value="preview"),
            replace(self.observed, source_sha256="0" * 64),
            replace(self.observed, caller_line=23),
            replace(self.observed, callback_line=17),
            replace(self.observed, observed_events=2),
            replace(self.observed, unique_action=False),
            replace(self.observed, expected_outcome_observed=False),
        ):
            with self.subTest(observation=observation):
                self.assertIsNone(corroborate_dialog_observation(self.source, self.finding, observation))

    def test_corroborates_source_write_and_rejects_contradictory_runtime_claim(self):
        self.source = self.source.replace(
            b'archive = gr.HTML(_actions(session["mode"]))',
            b'session["mode"] = "archive"\narchive_markup = _actions(session["mode"])\narchive = gr.HTML(archive_markup)',
        )
        tree = ast.parse(self.source)
        finding = next(item for item in analyze_python(tree, Path("app.py"))
                       if item.element_id == "event_archive_dismiss")
        observed = replace(self.observed, source_sha256=sha256(self.source).hexdigest(), caller_line=23)
        result = corroborate_dialog_observation(self.source, finding, observed)
        self.assertIsNotNone(result)
        self.assertEqual((result.state_assignment.line, result.state_assignment.value), (22, "archive"))

        contradictory = self.source.replace(b'session["mode"] = "archive"', b'session["mode"] = "preview"')
        changed_finding = next(item for item in analyze_python(ast.parse(contradictory), Path("app.py"))
                               if item.element_id == "event_archive_dismiss")
        observed = replace(observed, source_sha256=sha256(contradictory).hexdigest())
        self.assertIsNone(corroborate_dialog_observation(contradictory, changed_finding, observed))
