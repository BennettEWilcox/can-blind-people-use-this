import ast
import unittest

from cbput.dialog_state import StateAssignment, trace_state_assignment


class DialogStateTests(unittest.TestCase):
    def trace(self, prior, *, call='markup = render(session["mode"])'):
        source = "\n".join([*prior, call])
        line = len(prior) + 1
        return trace_state_assignment(ast.parse(source), read_line=line, expression="session['mode']",
                                      caller_line=line)

    def test_traces_latest_literal_and_preserves_write_location(self):
        result = self.trace(['session["mode"] = "preview"', 'session["mode"] = "archive"', 'label = "fixture"'])
        self.assertEqual(result, StateAssignment(2, "session['mode']", "archive"))

    def test_abstains_after_uncertain_effects(self):
        for effect in (
            'update(session)', 'session = replacement', 'alias = session',
            'session["other"] = update()', 'session["mode"] = states["ARCHIVE"]',
            'if condition:\n    session["mode"] = "preview"',
        ):
            with self.subTest(effect=effect):
                self.assertIsNone(self.trace(['session["mode"] = "archive"', effect]))

    def test_does_not_assume_outer_block_or_nested_call_order(self):
        source = ast.parse('session["mode"] = "archive"\nif condition:\n    render(session["mode"])')
        self.assertIsNone(trace_state_assignment(
            source, read_line=3, expression="session['mode']", caller_line=3,
        ))
        self.assertIsNone(self.trace(['session["mode"] = "archive"'],
                                     call='publish(update(), render(session["mode"]))'))

    def test_ignores_over_budget_predecessors(self):
        self.assertIsNone(self.trace(['session["mode"] = "archive"', *['label = "fixture"'] * 13]))
