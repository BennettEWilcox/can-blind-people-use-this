import unittest

from cbput.analyzers.intent_evidence import (
    associated_identifiers, callback_identifiers, collect_functional_intent,
)
from cbput.analyzers.remediation_context import CallbackContext, ControlContext
from cbput.models import Finding


class IntentEvidenceTests(unittest.TestCase):
    finding = Finding("CBPUT-GR001", "app.py", 10, 1, "warning", "high", "", "", "")

    def test_supported_callback_expressions(self):
        for expression in ("save_file", "controller.store.save_file",
                           "lambda path: save_file(path)",
                           "lambda path: controller.save_file(path, overwrite=False)"):
            with self.subTest(expression=expression):
                self.assertEqual(callback_identifiers(expression), ("save_file",))

    def test_unsupported_callback_expressions(self):
        for expression in ("", "None", "save_file(", "save_file(path)", "get_store().save_file",
                           "stores[0].save_file", "lambda: get_store().save_file()",
                           "lambda: save_file(get_path())", "lambda: save_file(*paths)",
                           "lambda: save_file(**options)", "lambda: save_file() if ready else cancel()"):
            with self.subTest(expression=expression):
                self.assertEqual(callback_identifiers(expression), ())

    def test_associated_expressions_only_yield_direct_names(self):
        self.assertEqual(associated_identifiers("state"), ("state",))
        self.assertEqual(associated_identifiers("(state, file_list)"), ("state", "file_list"))
        self.assertEqual(associated_identifiers("[state, obj.attr, values[0], *others]"), ("state",))
        self.assertEqual(associated_identifiers("make_outputs(state)"), ())

    def test_associations_preserve_role_and_line_without_creating_actions(self):
        callback = CallbackContext("click", "lambda: factory().delete_file()", 20,
                                   "[delete_file]", "save_profile", 30, ("reset_cache",))
        result = collect_functional_intent(ControlContext(self.finding, "gr.Button", callbacks=(callback,)))
        self.assertEqual([(item.origin, item.expression, item.line, item.action, item.target)
                          for item in result.evidence], [
            ("callback_input", "delete_file", 20, "", "file"),
            ("callback_output", "save_profile", 20, "", "profile"),
            ("callback_parameter", "reset_cache", 30, "", "cache"),
        ])
        self.assertIn("Callback expression at line 20 is unsupported.", result.uncertainties)
        self.assertTrue(any("Insufficient evidence" in note for note in result.uncertainties))

    def test_control_element_and_callback_provenance(self):
        callback = CallbackContext("click", "lambda: controller.save_file()", 20)
        result = collect_functional_intent(ControlContext(
            self.finding, "gr.Button", "save_file_btn", element_id="save-file", callbacks=(callback,),
        ))
        self.assertEqual([(item.origin, item.expression, item.line, item.strength)
                          for item in result.evidence], [
            ("control_variable", "save_file_btn", 10, "suggestive"),
            ("element_id", "save-file", 10, "suggestive"),
            ("callback_identifier", "lambda: controller.save_file()", 20, "suggestive"),
        ])

    def test_missing_intent_preserves_context_and_callback_uncertainties(self):
        callback = CallbackContext("click", "None", 20, uncertainties=("No Python callback specified.",))
        result = collect_functional_intent(ControlContext(
            self.finding, "gr.Button", "gr_btn_1", element_id_expression="f'btn_{i}'",
            callbacks=(callback,), uncertainties=("Element ID is not a direct string literal.",),
        ))
        self.assertEqual(result.evidence, ())
        self.assertEqual(result.uncertainties[:2], (
            "Element ID is not a direct string literal.",
            "Callback at line 20: No Python callback specified.",
        ))
        self.assertIn("Insufficient evidence", result.uncertainties[2])

    def test_ebook2audiobook_control_patterns(self):
        # Reduced source-context fixtures based on the five frozen benchmark controls.
        cases = (
            ("acc_reset_btn", 757, "lambda session, _i=i: _click_reset_block(session, _i)",
             "[gr_session]", "[acc_text]", {"reset"}),
            ("gr_deletion_cancel_btn", 5526, "_click_gr_deletion",
             "[gr_session, gr_voice_list]", "[gr_modal]", {"cancel", "delete"}),
            ("gr_deletion_confirm_btn", 5520, "_click_gr_deletion",
             "[gr_session, gr_data_field_hidden]", "[gr_modal]", {"confirm", "delete"}),
            ("gr_override_cancel_btn", 5314, "_click_gr_override_cancel_btn",
             "[gr_session]", "[gr_modal]", {"cancel"}),
            ("gr_override_confirm_btn", 5322, "_click_gr_override_confirm_btn",
             "[gr_session, gr_event]", "[gr_modal, gr_audiobook_list]", {"confirm"}),
        )
        for variable, line, expression, inputs, outputs, actions in cases:
            with self.subTest(variable=variable):
                result = collect_functional_intent(ControlContext(
                    self.finding, "gr.Button", variable,
                    callbacks=(CallbackContext("click", expression, line, inputs, outputs),),
                ))
                self.assertEqual({item.action for item in result.evidence if item.action}, actions)
                self.assertTrue(all(item.strength == "suggestive" for item in result.evidence))
                self.assertEqual(result.conflicts, ())
                self.assertTrue(any(item.origin == "callback_output" and not item.action
                                    for item in result.evidence))
                self.assertTrue(any(item.origin == "callback_identifier" and item.line == line
                                    and item.expression == expression for item in result.evidence))
