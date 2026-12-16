"""Conservative native HTML naming evidence contracts."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from cbput.scanner import scan_path
from cbput.reporters.filters import filter_result
from cbput.reporters.json import render_json
from cbput.reporters.text import render_text
from cbput.reporters.markdown import render_markdown
from cbput.reporters.sarif import render_sarif


BUTTON = "CBPUT-HTML001"
LINK = "CBPUT-HTML002"
FORM = "CBPUT-HTML003"


class HTMLNamingTests(unittest.TestCase):

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)

    def scan(self, source, filename="index.html"):
        path = self.root / filename
        path.write_bytes(source.encode("utf-8"))
        result = scan_path(path)

        self.assertEqual(result.errors, [])
        self.assertEqual(result.coverage.analyzed_files, 1)
        self.assertEqual(result.coverage.unsupported_files, 0)

        return result

    def named(self, source):
        result = self.scan(source)
        self.assertEqual(result.findings, [])
        self.assertEqual(result.observations, [])
        return result

    def absent(self, source, rule):
        result = self.scan(source)
        self.assertEqual(len(result.findings), 1)
        self.assertEqual(result.findings[0].rule_id, rule)
        self.assertEqual(result.observations, [])
        return result.findings[0]

    def indeterminate(self, source, rule):
        result = self.scan(source)
        self.assertEqual(result.findings, [])
        self.assertEqual(len(result.observations), 1)
        observation = result.observations[0]
        self.assertEqual(observation.rule_id, rule)
        self.assertEqual(observation.state, "indeterminate")
        self.assertTrue(observation.reason)
        return result

    def test_button_without_name(self):
        self.absent("<button></button>", BUTTON)

    def test_button_whitespace_only(self):
        self.absent("<button> \t </button>", BUTTON)

    def test_button_visible_text(self):
        self.named("<button>Play</button>")

    def test_button_explicit_aria_label(self):
        self.named('<button aria-label="Play"></button>')

    def test_button_empty_aria_label_with_text(self):
        self.named('<button aria-label="">Play</button>')

    def test_button_title_fallback(self):
        self.named('<button title="Play"></button>')

    def test_button_description_is_not_name(self):
        self.absent(
            '<button aria-description="Plays audio"></button>',
            BUTTON,
        )

    def test_button_nested_text(self):
        self.named("<button><span>Play</span></button>")

    def test_button_image_alternative(self):
        self.named(
            '<button><img src="play.png" alt="Play"></button>'
        )

    def test_button_decorative_image(self):
        self.absent(
            '<button><img src="play.png" alt=""></button>',
            BUTTON,
        )

    def test_button_hidden_descendant(self):
        self.absent(
            '<button><span aria-hidden="true">'
            'Play</span></button>',
            BUTTON,
        )

    def test_labelledby_valid_reference(self):
        self.named(
            '<span id="name">Play</span>'
            '<button aria-labelledby="name"></button>'
        )

    def test_labelledby_multiple_references(self):
        self.named(
            '<span id="a">Play</span>'
            '<span id="b">audio</span>'
            '<button aria-labelledby="a b"></button>'
        )

    def test_labelledby_hidden_reference(self):
        self.named(
            '<span id="name" hidden>Play</span>'
            '<button aria-labelledby="name"></button>'
        )

    def test_labelledby_duplicate_reference(self):
        self.indeterminate(
            '<span id="name">Play</span>'
            '<span id="name">Pause</span>'
            '<button aria-labelledby="name"></button>',
            BUTTON,
        )

    def test_labelledby_unresolved_reference(self):
        self.indeterminate(
            '<button aria-labelledby="missing"></button>',
            BUTTON,
        )

    def test_labelledby_cycle(self):
        self.indeterminate(
            '<button id="a" aria-labelledby="b"></button>'
            '<span id="b" aria-labelledby="a"></span>',
            BUTTON,
        )

    def test_template_expression(self):
        self.indeterminate(
            '<button>{{ action }}</button>',
            BUTTON,
        )

    def test_duplicate_naming_attributes(self):
        self.indeterminate(
            '<button aria-label="Play" '
            'aria-label="Pause"></button>',
            BUTTON,
        )

    def test_external_style_dependency(self):
        self.indeterminate(
            '<button><span class="dynamic">'
            'Play</span></button>',
            BUTTON,
        )

    def test_unsupported_descendant(self):
        self.indeterminate(
            '<button><svg></svg></button>',
            BUTTON,
        )

    def test_named_link(self):
        self.named('<a href="/home">Home</a>')

    def test_unnamed_link(self):
        self.absent('<a href="/home"></a>', LINK)

    def test_anchor_without_href(self):
        self.named('<a id="section"></a>')

    def test_link_explicit_name(self):
        self.named(
            '<a href="/home" aria-label="Home"></a>'
        )

    def test_text_input_without_label(self):
        self.absent('<input type="text">', FORM)

    def test_explicit_native_label(self):
        self.named(
            '<label for="email">Email</label>'
            '<input id="email" type="email">'
        )

    def test_implicit_native_label(self):
        self.named(
            '<label>Email<input type="email"></label>'
        )

    def test_checkbox_without_label(self):
        self.absent('<input type="checkbox">', FORM)

    def test_radio_with_label(self):
        self.named(
            '<label><input type="radio">Yes</label>'
        )

    def test_select_without_label(self):
        self.absent(
            '<select><option>Red</option></select>',
            FORM,
        )

    def test_select_with_label(self):
        self.named(
            '<label for="color">Color</label>'
            '<select id="color">'
            '<option>Red</option></select>'
        )

    def test_textarea_content_is_not_name(self):
        self.absent(
            '<textarea>Example content</textarea>',
            FORM,
        )

    def test_submit_default_name(self):
        self.named('<input type="submit">')

    def test_reset_default_name(self):
        self.named('<input type="reset">')

    def test_input_button_value(self):
        self.named('<input type="button" value="Play">')

    def test_input_button_without_value(self):
        self.absent('<input type="button">', FORM)

    def test_image_input_alt(self):
        self.named(
            '<input type="image" src="go.png" alt="Go">'
        )

    def test_hidden_input_excluded(self):
        self.named('<input type="hidden" value="123">')

    def test_utf8_byte_column(self):
        finding = self.absent(
            '<p>再生</p><button></button>',
            BUTTON,
        )

        expected = len('<p>再生</p>'.encode("utf-8")) + 1

        self.assertEqual(finding.line, 1)
        self.assertEqual(finding.column, expected)

    def test_crlf_line_coordinate(self):
        finding = self.absent(
            '<p>Text</p>\r\n<button></button>',
            BUTTON,
        )

        self.assertEqual(finding.line, 2)
        self.assertEqual(finding.column, 1)

    def test_entities_and_unicode(self):
        self.named(
            '<button>再生 &amp; 停止</button>'
        )

    def test_html_extension_case(self):
        result = self.scan(
            '<button>Play</button>',
            filename="INDEX.HTML",
        )

        self.assertEqual(result.findings, [])

    def test_document_local_reference(self):
        (self.root / "other.html").write_text(
            '<span id="name">Play</span>',
            encoding="utf-8",
        )

        self.indeterminate(
            '<button aria-labelledby="name"></button>',
            BUTTON,
        )

    def test_all_report_formats_preserve_uncertainty(self):
        result = self.indeterminate(
            '<button aria-labelledby="missing"></button>',
            BUTTON,
        )

        filtered = filter_result(
            result,
            confidence="high",
            status="unresolved",
        )

        self.assertEqual(
            filtered.observations,
            result.observations,
        )

        report = json.loads(render_json(filtered))
        self.assertEqual(len(report["observations"]), 1)

        sarif = json.loads(
            render_sarif(filtered, self.root)
        )

        self.assertEqual(
            len(sarif["runs"][0]["properties"]["observations"]),
            1,
        )

        for render in (render_text, render_markdown):
            output = render(filtered).lower()
            self.assertIn("indeterminate", output)
            self.assertIn("review", output)

    def test_strict_coverage_rejects_uncertainty(self):
        path = self.root / "index.html"

        path.write_text(
            '<button aria-labelledby="missing"></button>',
            encoding="utf-8",
        )

        process = subprocess.run(
            [
                sys.executable, "-B", "-m", "cbput",
                "scan", str(path),
                "--strict-coverage",
                "--format", "json",
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )

        self.assertEqual(process.returncode, 3)

        report = json.loads(process.stdout)

        self.assertIn("observations", report)
        self.assertEqual(len(report["observations"]), 1)

    def test_mixed_python_html_coverage(self):
        (self.root / "app.py").write_text(
            "value = 1\n",
            encoding="utf-8",
        )

        (self.root / "index.html").write_text(
            "<button>Play</button>",
            encoding="utf-8",
        )

        result = scan_path(self.root)

        self.assertEqual(result.errors, [])
        self.assertEqual(result.coverage.analyzed_files, 2)
        self.assertEqual(result.files_analyzed, 1)
        self.assertIn("CBPUT-GR001", result.active_rules)
        self.assertIn(BUTTON, result.active_rules)


if __name__ == "__main__":
    unittest.main()
