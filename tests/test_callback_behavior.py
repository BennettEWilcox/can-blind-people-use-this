import ast
from pathlib import Path
from textwrap import dedent
import unittest

from cbput.analyzers.callback_behavior import investigate_control
from cbput.analyzers.python import analyze_python


def investigate(source):
    tree = ast.parse(dedent(source).strip())
    return [investigate_control(tree, finding) for finding in analyze_python(tree, Path("app.py"))]


class CallbackBehaviorTests(unittest.TestCase):
    def test_shared_callback_preserves_arguments_and_branch_provenance(self):
        cancel, confirm = investigate("""
            import gradio as gr
            def change(method=None):
                if method is None:
                    return gr.update(visible=False)
                return gr.update(visible=True)
            details_panel = gr.Column()
            decision = gr.State()
            cancel_btn = gr.Button("✗")
            confirm_btn = gr.Button("✓")
            cancel_btn.click(change, inputs=[], outputs=details_panel)
            confirm_btn.click(change, inputs=[decision], outputs=details_panel)
        """)
        first, second = cancel.callbacks[0], confirm.callbacks[0]
        self.assertTrue(first.shared and second.shared)
        self.assertEqual(first.definition_line, 2)
        self.assertEqual((first.arguments[0].origin, first.arguments[0].line), ("default", 2))
        self.assertEqual((second.arguments[0].origin, second.arguments[0].line), ("event input", 11))
        self.assertEqual(first.conditions, ((3, "method is None", True),))
        self.assertEqual(second.conditions, ((3, "method is None", None),))
        self.assertEqual([(c.target, c.target_line, c.value, c.line) for c in first.changes],
                         [("details_panel", 6, False, 4)])
        self.assertEqual({c.value for c in second.changes}, {True, False})
        self.assertTrue(any("different modeled effects" in note for note in second.uncertainties))

    def test_literal_value_updates_and_no_update_keep_output_positions(self):
        result, = investigate("""
            import gradio as gr
            active = gr.Checkbox()
            search = gr.Textbox()
            trigger = gr.Button("!")
            trigger.click(lambda: (gr.skip(), gr.update(value="")), outputs=[active, search])
        """)
        change, = result.callbacks[0].changes
        self.assertEqual((change.target, change.property, change.value), ("search", "value", ""))
        self.assertEqual(result.callbacks[0].uncertainties, ())

    def test_proxy_indicators_are_source_observations(self):
        result, = investigate("""
            import gradio as gr
            details = gr.Column()
            trigger = gr.Button("!", visible=False)
            trigger.click(lambda: gr.update(visible=False), outputs=details, js="() => []")
        """)
        self.assertIn("explicitly hidden", result.proxy_indicators[0])
        self.assertIn("JavaScript", result.proxy_indicators[1])

    def test_calls_and_mutations_do_not_become_proven_effects(self):
        result, = investigate("""
            import gradio as gr
            def remove(item):
                item.clear()
                return gr.update(visible=False)
            item = gr.State()
            details = gr.Column()
            button = gr.Button("!")
            button.click(remove, inputs=item, outputs=details)
        """)
        self.assertEqual(result.callbacks[0].changes, ())
        self.assertTrue(any("Unsupported callback statement" in note for note in result.callbacks[0].uncertainties))

    def test_shadowed_gradio_does_not_prove_update(self):
        result, = investigate("""
            import gradio as gr
            def fake(gr):
                return gr.update(visible=False)
            details = gr.Column()
            button = gr.Button("!")
            button.click(fake, inputs=details, outputs=details)
        """)
        self.assertEqual(result.callbacks[0].changes, ())
        self.assertIn("unsupported effects", result.callbacks[0].uncertainties[0])

    def test_unresolved_callback_is_preserved(self):
        result, = investigate("""
            import gradio as gr
            button = gr.Button("!")
            button.click(controller.change)
        """)
        self.assertIsNone(result.callbacks[0].definition_line)
        self.assertTrue(result.callbacks[0].uncertainties)

    def test_conditions_in_unsupported_blocks_are_retained_without_effect_claims(self):
        result, = investigate("""
            import gradio as gr
            def change(method=None):
                try:
                    if method is None:
                        return gr.update(visible=False)
                except Exception:
                    pass
            details = gr.Column()
            button = gr.Button("!")
            button.click(change, outputs=details)
        """)
        self.assertEqual(result.callbacks[0].conditions, ((4, "method is None", None),))
        self.assertEqual(result.callbacks[0].changes, ())

    def test_framework_attribute_reassignment_blocks_modeled_effects(self):
        result, = investigate("""
            import gradio as gr
            gr.update = custom_update
            details = gr.Column()
            button = gr.Button("!")
            button.click(lambda: gr.update(visible=False), outputs=details)
        """)
        self.assertEqual(result.callbacks[0].changes, ())
        self.assertTrue(result.callbacks[0].uncertainties)
