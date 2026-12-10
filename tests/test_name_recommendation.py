import unittest

from cbput.name_recommendation import recommend_name
from tests.test_callback_behavior import investigate


class NameRecommendationTests(unittest.TestCase):
    def test_show_and_hide_follow_effect_not_button_identifier(self):
        for visible, expected in ((True, "Show Details panel"), (False, "Hide Details panel")):
            with self.subTest(visible=visible):
                result, = investigate(f"""
                    import gradio as gr
                    pane = gr.Accordion(label="Details panel")
                    delete_btn = gr.Button("!")
                    delete_btn.click(lambda: gr.update(visible={visible}), outputs=pane)
                """)
                recommendation = recommend_name(result)
                self.assertEqual((recommendation.disposition, recommendation.name), ("recommend", expected))
                self.assertEqual(recommendation.evidence[0].target, "pane")
                self.assertEqual(recommendation.evidence[0].line, 4)

    def test_clear_textbox_uses_explicit_target_label(self):
        result, = investigate("""
            import gradio as gr
            query = gr.Textbox(label="Search query")
            reset = gr.Button("!")
            reset.click(lambda: gr.update(value=""), outputs=query)
        """)
        self.assertEqual(recommend_name(result).name, "Clear Search query")

    def test_preserves_existing_readable_name(self):
        result, = investigate("""
            import gradio as gr
            query = gr.Textbox(label="Search query")
            reset = gr.Button("!")
            reset.click(lambda: gr.update(value=""), outputs=query)
        """)
        recommendation = recommend_name(result, existing_name="Clear query")
        self.assertEqual(recommendation.disposition, "preserve")
        self.assertIsNone(recommendation.name)

    def test_does_not_turn_identifier_into_target_name(self):
        result, = investigate("""
            import gradio as gr
            details = gr.Column()
            hide_details = gr.Button("!")
            hide_details.click(lambda: gr.update(visible=False), outputs=details)
        """)
        self.assertEqual(recommend_name(result).disposition, "abstain")

    def test_does_not_infer_action_from_callback_identifier(self):
        result, = investigate("""
            import gradio as gr
            hide_details = gr.Button("!")
            hide_details.click(controller.hide_details)
        """)
        self.assertIsNone(recommend_name(result).name)

    def test_hidden_trigger_does_not_get_a_name_recommendation(self):
        result, = investigate("""
            import gradio as gr
            pane = gr.Accordion(label="Details panel")
            button = gr.Button("!", visible=False)
            button.click(lambda: gr.update(visible=True), outputs=pane)
        """)
        self.assertEqual(recommend_name(result).disposition, "abstain")

    def test_multiple_effects_are_not_collapsed_to_a_single_name(self):
        result, = investigate("""
            import gradio as gr
            pane = gr.Accordion(label="Details panel")
            query = gr.Textbox(label="Search query")
            button = gr.Button("!")
            button.click(lambda: (gr.update(visible=True), gr.update(value="")), outputs=[pane, query])
        """)
        self.assertEqual(recommend_name(result).disposition, "abstain")
