from dataclasses import replace
import unittest

from cbput.name_recommendation import NamingConfidence, recommend_name
from tests.test_callback_behavior import investigate


class NamingConfidenceTests(unittest.TestCase):
    def setUp(self):
        self.behavior, = investigate("""
            import gradio as gr
            pane = gr.Accordion(label="Details panel")
            trigger = gr.Button("!")
            trigger.click(lambda: gr.update(visible=False), outputs=pane)
        """)

    def test_supported_recommendation_remains_source_only(self):
        result = recommend_name(self.behavior)
        self.assertEqual(result.confidence, NamingConfidence("high", "source_supported", "source_supported"))
        self.assertIn("rendered verification", result.reason)

    def test_detection_is_assessed_separately(self):
        context = self.behavior.context
        behavior = replace(self.behavior, context=replace(context, finding=replace(context.finding, confidence="low")))
        result = recommend_name(behavior)
        self.assertEqual(result.confidence, NamingConfidence("low", "source_supported", "withheld"))
        self.assertEqual((result.disposition, result.name), ("review", None))

    def test_strong_detection_does_not_raise_insufficient_interpretation(self):
        behavior, = investigate("""
            import gradio as gr
            hide_details = gr.Button("!")
            hide_details.click(controller.hide_details)
        """)
        result = recommend_name(behavior)
        self.assertEqual(result.confidence, NamingConfidence("high", "insufficient", "withheld"))
        self.assertEqual((result.disposition, result.name), ("abstain", None))

    def test_conflicting_effects_do_not_produce_a_stable_name(self):
        behavior, = investigate("""
            import gradio as gr
            def action(choice):
                if choice is None:
                    return gr.update(visible=False)
                return gr.update(visible=True)
            pane = gr.Accordion(label="Details panel")
            decision = gr.State()
            trigger = gr.Button("!")
            trigger.click(action, inputs=decision, outputs=pane)
        """)
        result = recommend_name(behavior)
        self.assertEqual(result.confidence, NamingConfidence("high", "conflicting", "withheld"))
        self.assertEqual((result.disposition, result.name), ("review", None))
        self.assertEqual({item.value for item in result.evidence}, {True, False})

    def test_proxy_requires_review_even_with_a_supported_effect(self):
        behavior = replace(self.behavior, proxy_indicators=("Possible indirect control",))
        result = recommend_name(behavior)
        self.assertEqual(result.confidence, NamingConfidence("high", "ambiguous", "withheld"))
        self.assertEqual((result.disposition, result.name), ("review", None))
        self.assertTrue(result.evidence)

    def test_preservation_does_not_claim_name_adequacy_or_recommendation_confidence(self):
        result = recommend_name(self.behavior, existing_name="Close details")
        self.assertEqual(result.confidence, NamingConfidence("high", "source_supported", "not_applicable"))
        self.assertEqual((result.disposition, result.name), ("preserve", None))

    def test_unnamed_target_can_have_a_modeled_effect_but_no_recommendation(self):
        callback, = self.behavior.callbacks
        action, = callback.changes
        behavior = replace(self.behavior, callbacks=(replace(callback, changes=(replace(action, target_label=""),)),))
        result = recommend_name(behavior)
        self.assertEqual(result.confidence, NamingConfidence("high", "source_supported", "withheld"))
        self.assertEqual((result.disposition, result.name), ("abstain", None))

    def test_event_cancellation_requires_review(self):
        behavior, = investigate("""
            import gradio as gr
            pane = gr.Accordion(label="Details panel")
            trigger = gr.Button("!")
            trigger.click(lambda: gr.update(visible=False), outputs=pane, cancels=other_event)
        """)
        result = recommend_name(behavior)
        self.assertEqual((result.disposition, result.name), ("review", None))
        self.assertIn("cancellation", behavior.proxy_indicators[0])

    def test_batched_callback_requires_review(self):
        behavior, = investigate("""
            import gradio as gr
            pane = gr.Accordion(label="Details panel")
            trigger = gr.Button("!")
            trigger.click(lambda: gr.update(visible=False), outputs=pane, batch=True)
        """)
        result = recommend_name(behavior)
        self.assertEqual((result.disposition, result.name), ("review", None))
        self.assertIn("batching", behavior.proxy_indicators[0])
