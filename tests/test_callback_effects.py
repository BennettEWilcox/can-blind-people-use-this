import unittest

from tests.test_callback_behavior import investigate


class CallbackEffectsTests(unittest.TestCase):
    def test_resolves_helper_call_and_retains_argument_and_return_lines(self):
        result, = investigate("""
            import gradio as gr
            def update(flag):
                if flag is True:
                    return 'not modeled'
                if flag == False:
                    return gr.update(visible=False)
                return gr.skip()
            panel = gr.Column()
            trigger = gr.Button('!')
            trigger.click(lambda: update(False), outputs=panel)
        """)
        effects = result.callbacks[0].body_effects
        helper = next(effect for effect in effects if effect.arguments)
        self.assertEqual((helper.line, helper.arguments), (10, (("flag", "False"),)))
        # Python identity against True is outside the bounded comparator.
        self.assertIn((4, "conditional", (10,)),
                      [(effect.line, effect.status, effect.via) for effect in effects])

    def test_known_helper_argument_selects_one_return(self):
        result, = investigate("""
            import gradio as gr
            def choose(mode):
                if mode == 'hide':
                    return 'hidden'
                return 'visible'
            trigger = gr.Button('!')
            trigger.click(lambda: choose('hide'))
        """)
        returns = [item for item in result.callbacks[0].body_effects if item.kind == "return" and item.via]
        self.assertEqual([(item.line, item.expression, item.status) for item in returns],
                         [(4, "'hidden'", "established")])

    def test_state_mutations_retain_alternative_guards(self):
        result, = investigate("""
            import gradio as gr
            def act(state):
                if state['running']:
                    state['mode'] = 'paused'
                else:
                    state.mode = 'playing'
                return state
            state = gr.State()
            trigger = gr.Button('!')
            trigger.click(act, inputs=state)
        """)
        effects = result.callbacks[0].body_effects
        mutations = [item for item in effects if item.kind == "mutation"]
        self.assertEqual([item.target for item in mutations], ["state['mode']", "state.mode"])
        self.assertTrue(all(item.status == "conditional" for item in mutations))
        self.assertIn("is False", mutations[1].guards[0])
        self.assertEqual(effects[-1].status, "established")

    def test_opaque_calls_and_recursion_do_not_expand(self):
        result, = investigate("""
            import gradio as gr
            def act():
                client.run()
                return act()
            trigger = gr.Button('!')
            trigger.click(act)
        """)
        callback = result.callbacks[0]
        self.assertEqual([(item.expression, item.status) for item in callback.body_effects if item.kind == "call"],
                         [("client.run()", "unresolved"), ("act()", "unresolved")])
        self.assertEqual(callback.changes, ())

    def test_try_paths_and_following_return_remain_conditional(self):
        result, = investigate("""
            import gradio as gr
            def act():
                try:
                    state['value'] = 1
                except Exception:
                    return None
                return 2
            trigger = gr.Button('!')
            trigger.click(act)
        """)
        callback = result.callbacks[0]
        self.assertTrue(callback.body_uncertainties)
        self.assertEqual({item.status for item in callback.body_effects}, {"conditional"})
