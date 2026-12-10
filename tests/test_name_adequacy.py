import unittest

from cbput.name_adequacy import FunctionalAction, assess_name
from cbput.name_recommendation import recommend_name
from tests.test_callback_behavior import investigate


class NameAdequacyTests(unittest.TestCase):
    def test_empty_and_unobserved_names_are_distinct(self):
        self.assertEqual(assess_name("", ()).status, "missing")
        self.assertEqual(assess_name(None, ()).status, "indeterminate")
        self.assertEqual(assess_name("✓", ()).status, "indeterminate")

    def test_adequacy_ignores_style_and_supported_synonym(self):
        action = FunctionalAction("show", "Details panel", "fixture return on line 4")
        self.assertEqual(assess_name("DISPLAY details-panel!", (action,)).status, "adequate")

    def test_readable_name_can_be_functionally_misleading(self):
        action = FunctionalAction("hide", "Details panel", "fixture return on line 4")
        self.assertEqual(assess_name("Show details panel", (action,)).status, "misleading")
        self.assertEqual(assess_name("Show tools", (action,)).status, "indeterminate")
        self.assertEqual(assess_name("Details", (action,)).status, "indeterminate")

    def test_dynamic_names_are_compared_only_in_observed_state(self):
        actions = (
            FunctionalAction("play", "", "Paused fixture", state="paused"),
            FunctionalAction("pause", "", "Playing fixture", state="playing"),
        )
        self.assertEqual(assess_name("Play", actions, state="paused").status, "adequate")
        self.assertEqual(assess_name("Play", actions, state="playing").status, "misleading")
        self.assertEqual(assess_name("Play", actions).status, "indeterminate")
        self.assertEqual(assess_name("Play", actions, state="buffering").status, "indeterminate")

    def test_conflicting_or_unproven_evidence_stays_indeterminate(self):
        first = FunctionalAction("hide", "details", "source path one")
        second = FunctionalAction("show", "details", "source path two")
        self.assertEqual(assess_name("Show details", (first, second)).status, "indeterminate")
        self.assertEqual(assess_name("Show details", (FunctionalAction("show", "details", ""),)).status,
                         "indeterminate")

    def test_misleading_name_is_referred_for_review_without_a_replacement(self):
        result, = investigate("""
            import gradio as gr
            panel = gr.Accordion(label="Details panel")
            trigger = gr.Button("!")
            trigger.click(lambda: gr.update(visible=False), outputs=panel)
        """)
        misleading = recommend_name(result, existing_name="Show Details panel")
        self.assertEqual((misleading.disposition, misleading.name), ("review", None))
        self.assertEqual(misleading.adequacy.status, "misleading")
        adequate = recommend_name(result, existing_name="Hide details panel")
        self.assertEqual((adequate.disposition, adequate.name), ("preserve", None))
        self.assertEqual(adequate.adequacy.status, "adequate")

    def test_supplied_empty_rendered_name_takes_precedence_over_readable_source_label(self):
        from dataclasses import replace

        result, = investigate("""
            import gradio as gr
            panel = gr.Accordion(label="Details panel")
            trigger = gr.Button("!")
            trigger.click(lambda: gr.update(visible=False), outputs=panel)
        """)
        result = replace(result, context=replace(result.context, label="Hide details panel"))
        observation = recommend_name(result, existing_name="")
        self.assertEqual(observation.adequacy.status, "missing")
        self.assertEqual(observation.disposition, "recommend")
