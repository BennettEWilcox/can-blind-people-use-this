import unittest

from cbput.functional_intent import IntentEvidence, aggregate_intent
from cbput.models import Finding


class FunctionalIntentTests(unittest.TestCase):
    finding = Finding("CBPUT-GR001", "app.py", 10, 1, "warning", "high", "", "", "")

    def test_evidence_requires_provenance_and_strength(self):
        for data in (("", "name", 1, "suggestive"), ("input", "", 1, "suggestive"),
                     ("input", "name", 0, "suggestive"), ("input", "name", True, "suggestive"),
                     ("input", "name", 1, "verified")):
            with self.subTest(data=data), self.assertRaises(ValueError):
                IntentEvidence(*data)

    def test_associated_object_does_not_supply_an_action(self):
        item = IntentEvidence("callback_output", "list", 20, "suggestive", target="list")
        intent = aggregate_intent(self.finding, [item], uncertainties=("Existing uncertainty.",))
        self.assertEqual(intent.finding, self.finding)
        self.assertEqual(intent.evidence, (item,))
        self.assertEqual(intent.uncertainties[0], "Existing uncertainty.")
        self.assertIn("Insufficient evidence", intent.uncertainties[1])
        self.assertEqual(intent.conflicts, ())

    def test_preserves_provenance_strength_and_order(self):
        evidence = tuple(
            IntentEvidence(origin, "save_file", line, strength, "save", "file")
            for origin, line, strength in (
                ("control", 10, "suggestive"), ("event", 20, "corroborating"),
                ("behavior", 30, "behavioral"),
            )
        )
        intent = aggregate_intent(self.finding, iter(evidence))
        self.assertEqual(intent.evidence, evidence)
        self.assertEqual(intent.uncertainties, ())

    def test_multiple_suggestive_hints_stay_suggestive(self):
        evidence = (
            IntentEvidence("control", "save_file", 10, "suggestive", "save", "file"),
            IntentEvidence("callback", "save_file", 20, "suggestive", "save", "file"),
        )
        intent = aggregate_intent(self.finding, evidence)
        self.assertEqual(intent.evidence, evidence)
        self.assertIn("suggestive evidence only", intent.uncertainties[0])

    def test_related_actions_are_compatible(self):
        for action in ("confirm", "cancel"):
            with self.subTest(action=action):
                intent = aggregate_intent(self.finding, (
                    IntentEvidence("control", f"{action}_delete_file", 10, "suggestive", action, "file"),
                    IntentEvidence("callback", "delete_file", 20, "suggestive", "delete", "file"),
                ))
                self.assertEqual(intent.conflicts, ())
                self.assertTrue(any("relationship is unresolved" in note for note in intent.uncertainties))

    def test_opposed_actions_on_same_named_target_record_potential_conflict(self):
        intent = aggregate_intent(self.finding, (
            IntentEvidence("control", "open_file", 10, "suggestive", "open", "file"),
            IntentEvidence("callback", "close_file", 20, "suggestive", "close", "file"),
        ))
        self.assertEqual(intent.conflicts, ("Potentially conflicting action evidence for file: close and open.",))

    def test_different_or_unspecified_targets_preserve_ambiguity(self):
        for target in ("window", ""):
            with self.subTest(target=target):
                intent = aggregate_intent(self.finding, (
                    IntentEvidence("control", "open_file", 10, "suggestive", "open", "file"),
                    IntentEvidence("callback", "close", 20, "suggestive", "close", target),
                ))
                self.assertEqual(intent.conflicts, ())
                self.assertTrue(any("relationship is unresolved" in note for note in intent.uncertainties))

    def test_distinct_targets_for_one_action_are_retained(self):
        evidence = (
            IntentEvidence("control", "save_file", 10, "suggestive", "save", "file"),
            IntentEvidence("callback", "save_profile", 20, "suggestive", "save", "profile"),
        )
        intent = aggregate_intent(self.finding, evidence)
        self.assertEqual(intent.evidence, evidence)
        self.assertIn("An action is associated with several possible targets.", intent.uncertainties)
        self.assertEqual(intent.conflicts, ())
