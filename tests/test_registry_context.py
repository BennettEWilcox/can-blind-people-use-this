import ast
from pathlib import Path
from textwrap import dedent
import unittest

from cbput.analyzers.callback_behavior import investigate_control
from cbput.analyzers.python import analyze_python
from cbput.name_recommendation import recommend_name


def investigate(source):
    tree = ast.parse(dedent(source).strip())
    finding, = analyze_python(tree, Path("app.py"))
    return investigate_control(tree, finding)


class RegistryContextTests(unittest.TestCase):
    def test_literal_shared_slot_records_candidate_event_without_promoting_callback(self):
        result = investigate("""
            import gradio as gr
            from app import shared
            def build():
                shared.widgets['delete'] = gr.Button("!")
            def events():
                shared.widgets['delete'].click(confirm_delete)
        """)
        self.assertEqual(result.context.registry_target, "shared.widgets['delete']")
        hint, = result.context.registry_event_hints
        self.assertEqual((hint.line, hint.event, hint.callback), (6, "click", "confirm_delete"))
        self.assertEqual(result.callbacks, ())
        decision = recommend_name(result)
        self.assertEqual((decision.disposition, decision.name), ("review", None))
        self.assertIn("mutable control registry", decision.reason)

    def test_shadowed_owner_and_neighbor_slot_are_excluded(self):
        result = investigate("""
            import gradio as gr
            from app import shared
            shared.widgets['delete'] = gr.Button("!")
            shared.widgets['archive'].click(archive)
            def events(shared):
                shared.widgets['delete'].click(unrelated)
        """)
        self.assertEqual(result.context.registry_event_hints, ())

    def test_known_slot_replacement_withholds_event_hint(self):
        result = investigate("""
            import gradio as gr
            from app import shared
            shared.widgets['delete'] = gr.Button("!")
            shared.widgets['delete'] = substitute
            shared.widgets['delete'].click(confirm_delete)
        """)
        self.assertEqual(result.context.registry_event_hints, ())
        self.assertEqual(recommend_name(result).disposition, "review")

    def test_dynamic_key_is_not_treated_as_literal_slot(self):
        result = investigate("""
            import gradio as gr
            from app import shared
            shared.widgets[current_key] = gr.Button("!")
            shared.widgets['delete'].click(confirm_delete)
        """)
        self.assertEqual(result.context.registry_target, "")
        self.assertEqual(result.context.registry_event_hints, ())
