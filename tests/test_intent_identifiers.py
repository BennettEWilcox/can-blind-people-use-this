import unittest

from cbput.analyzers.intent_identifiers import identifier_tokens, interpret_identifier


class IntentIdentifierTests(unittest.TestCase):
    def test_snake_case(self):
        self.assertEqual(identifier_tokens("gr_delete_file_btn"), ("gr", "delete", "file", "btn"))

    def test_camel_case(self):
        self.assertEqual(interpret_identifier("onClickSaveDocument"), (("save",), ("document",)))

    def test_acronyms(self):
        self.assertEqual(interpret_identifier("UIExportPDFButton"), (("export",), ("pdf",)))

    def test_numeric_identifiers(self):
        self.assertEqual(identifier_tokens("HTML5Preview2"), ("html", "5", "preview", "2"))
        self.assertEqual(interpret_identifier("HTML5Preview2"), (("preview",), ("html",)))
        self.assertEqual(interpret_identifier("gr_btn_42"), ((), ()))

    def test_aliases_are_deduplicated(self):
        self.assertEqual(
            interpret_identifier("gr_prev_del_deletion_delete_item_btn"),
            (("previous", "delete"), ("item",)),
        )

    def test_hyphenated_element_id(self):
        self.assertEqual(interpret_identifier("save-document-btn"), (("save",), ("document",)))

    def test_unsupported_and_non_english_identifiers(self):
        for value in (None, "", "get.save", "delete files", "save_文書", "réinitialiser"):
            with self.subTest(value=value):
                self.assertEqual(interpret_identifier(value), ((), ()))
        self.assertEqual(interpret_identifier("guardar_archivo"), ((), ("guardar", "archivo")))
