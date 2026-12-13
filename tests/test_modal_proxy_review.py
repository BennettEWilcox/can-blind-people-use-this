import unittest
from pathlib import Path

from tests.test_callback_behavior import investigate


class DialogForwardingFixtureTests(unittest.TestCase):
    def setUp(self):
        self.source = Path(__file__).with_name("modal_proxy_source_fixture.txt").read_text(encoding="utf-8")

    def test_shared_callback_has_distinct_literal_forwarding_targets(self):
        cancel, confirm = investigate(self.source)
        for result, target in ((cancel, "archive_cancel"), (confirm, "archive_confirm")):
            forwarding = [
                link for link in result.proxy_relationships if link.kind == "click forwarding"
            ]
            self.assertEqual(
                [(link.target, link.certainty) for link in forwarding],
                [(target, "literal source match")],
            )
            self.assertIn("no native button semantics", forwarding[0].markup_note)
            self.assertTrue(
                any("Rendered identity is unresolved" in hint for hint in result.proxy_indicators)
            )

    def test_selector_mismatch_does_not_assign_forwarding(self):
        changed = self.source.replace("#archive_cancel", "#unrelated")
        cancel, confirm = investigate(changed)
        self.assertFalse(any(link.kind == "click forwarding" for link in cancel.proxy_relationships))
        self.assertTrue(any(link.kind == "click forwarding" for link in confirm.proxy_relationships))

    def test_duplicate_id_cannot_establish_unique_runtime_target(self):
        changed = self.source.replace('elem_id="archive_confirm"', 'elem_id="archive_cancel"')
        first, second = investigate(changed)
        for result in (first, second):
            self.assertTrue(any(link.target == "archive_cancel" for link in result.proxy_relationships))
            self.assertTrue(any("Multiple source declarations" in hint for hint in result.proxy_indicators))

    def test_two_matching_handlers_preserve_their_separate_locations(self):
        marker = '</div>\n    """)'
        addition = """<div onclick="document.querySelector('#archive_cancel').click()">back</div>"""
        changed = self.source.replace(marker, f"{addition}\n        {marker}")
        cancel, _ = investigate(changed)
        lines = {link.line for link in cancel.proxy_relationships if link.kind == "click forwarding"}
        self.assertEqual(len(lines), 2)
        self.assertTrue(any("Multiple source forwarding sites" in hint for hint in cancel.proxy_indicators))

    def test_handler_with_additional_activation_is_not_a_simple_forward(self):
        changed = self.source.replace(
            "document.querySelector('#archive_cancel').click()",
            "document.querySelector('#archive_cancel').click(); document.querySelector('#archive_confirm').click()",
        )
        cancel, confirm = investigate(changed)
        self.assertFalse(any(link.kind == "click forwarding" for link in cancel.proxy_relationships))
        self.assertEqual(
            sum(link.kind == "click forwarding" for link in confirm.proxy_relationships), 1
        )

    def test_existing_native_button_is_not_reported_as_nonsemantic_markup(self):
        changed = self.source.replace('<div class="action cancel"', '<button type="button" class="action cancel"')
        changed = changed.replace('✖</div>', '✖</button>')
        cancel, _ = investigate(changed)
        forwarding, = [link for link in cancel.proxy_relationships if link.kind == "click forwarding"]
        self.assertEqual(forwarding.markup_note, "")
