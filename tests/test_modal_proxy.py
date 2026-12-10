import unittest

from tests.test_callback_behavior import investigate


class ModalProxyTests(unittest.TestCase):
    def test_literal_html_forwarding_and_html_output_are_separate_evidence(self):
        result, = investigate('''
            import gradio as gr
            markup = """<div onclick="document.querySelector('#accept').click()">✓</div>"""
            dialog = gr.HTML(markup)
            button = gr.Button("!", elem_id="accept")
            button.click(lambda: gr.update(visible=False), outputs=dialog)
        ''')
        links = result.proxy_relationships
        self.assertEqual([(x.kind, x.line, x.certainty) for x in links],
                         [("click forwarding", 2, "literal source match"),
                          ("HTML event output", 5, "source component binding")])
        self.assertTrue(any("Rendered identity is unresolved" in hint for hint in result.proxy_indicators))

    def test_templated_selector_is_conditional(self):
        result, = investigate('''
            import gradio as gr
            def markup(mode):
                selector = f"#event_{mode}_accept"
                return f"""<div onclick="document.querySelector('{selector}').click()">✓</div>"""
            trigger = gr.Button("!", elem_id="event_archive_accept")
            trigger.click(lambda: None)
        ''')
        relationship, = result.proxy_relationships
        self.assertEqual((relationship.target, relationship.certainty),
                         ("event_archive_accept", "conditional template match"))

    def test_nonmatching_and_non_click_sources_do_not_create_proxy_evidence(self):
        result, = investigate('''
            import gradio as gr
            x = """<div onclick="document.querySelector('#other').click()">none</div>"""
            y = """<div onclick="document.querySelector('#target').focus()">none</div>"""
            trigger = gr.Button("!", elem_id="target")
        ''')
        self.assertEqual(result.proxy_relationships, ())

    def test_shared_registration_exposes_which_argument_differs(self):
        cancel, confirm = investigate("""
            import gradio as gr
            def submit(choice=None):
                return gr.skip()
            first = gr.Button("!")
            second = gr.Button("?")
            choice = gr.State()
            first.click(submit)
            second.click(submit, inputs=choice)
        """)
        other, = cancel.callbacks[0].shared_registrations
        self.assertEqual((other.line, other.differences), (8, ("choice",)))
        self.assertEqual(other.arguments, confirm.callbacks[0].arguments)

    def test_unverified_input_default_only_supports_conditional_observations(self):
        result, = investigate("""
            import gradio as gr
            def act(state, method=None):
                try:
                    if method is None:
                        state['mode'] = 'closed'
                    else:
                        state['mode'] = 'changed'
                except Exception:
                    return None
            trigger = gr.Button("!")
            trigger.click(act, inputs=dynamic_component)
        """)
        mutations = [effect for effect in result.callbacks[0].body_effects if effect.kind == "mutation"]
        self.assertEqual(len(mutations), 1)
        self.assertIn("'closed'", mutations[0].expression)
        self.assertEqual(mutations[0].status, "conditional")
        self.assertTrue(any("Assuming positional event binding" in guard for guard in mutations[0].guards))
