import unittest

from cbput.analyzers.html_source import parse_html_bytes
from cbput.analyzers.html_naming import evaluate_document


class HTMLSemanticsTests(unittest.TestCase):
    def results(self, source):
        document = parse_html_bytes(source.encode("utf-8"))
        return evaluate_document(document)

    def check(self, source, state, name=None):
        results = self.results(source)
        self.assertEqual(len(results), 1)
        evidence = results[0].evidence
        self.assertEqual(evidence.state, state)
        self.assertTrue(evidence.reason)
        if name is not None:
            self.assertEqual(evidence.name, name)

    def test_button_content(self):
        for source, state, name in [
            ("<button></button>", "absent", None),
            ("<button>  </button>", "absent", None),
            ("<button>Play</button>", "present", "Play"),
            (
                "<button>One <span>two</span> three</button>",
                "present", "One two three",
            ),
            (
                "<button>One<span>two</span>three</button>",
                "present", "Onetwothree",
            ),
        ]:
            with self.subTest(source=source):
                self.check(source, state, name)

    def test_entities_and_unicode(self):
        for source, name in [
            ("Play &amp; pause", "Play & pause"),
            ("Play &#38; pause", "Play & pause"),
            ("Play &#x26; pause", "Play & pause"),
            ("再生 &amp; 停止", "再生 & 停止"),
            ("&amp;lt;Play&amp;gt;", "&lt;Play&gt;"),
            ("&lt;Play&gt;", "<Play>"),
        ]:
            with self.subTest(source=source):
                self.check(
                    f"<button>{source}</button>",
                    "present", name,
                )

    def test_explicit_naming(self):
        self.check(
            '<button aria-label="Pause">Play</button>',
            "present", "Pause",
        )
        self.check(
            '<button aria-label="">Play</button>',
            "present", "Play",
        )
        self.check(
            '<button title="Play"></button>',
            "present", "Play",
        )
        self.check(
            '<button aria-description="Playback"></button>',
            "absent",
        )

    def test_reference_order(self):
        self.check(
            '<span id="a">Play</span>'
            '<span id="b">audio</span>'
            '<button aria-labelledby="b a"></button>',
            "present", "audio Play",
        )
        self.check(
            '<span id="a" hidden>Play</span>'
            '<button aria-labelledby="a"></button>',
            "present", "Play",
        )

    def test_reference_uncertainty(self):
        for source in [
            '<button aria-labelledby="missing"></button>',
            '<span id="a">One</span>'
            '<span id="a">Two</span>'
            '<button aria-labelledby="a"></button>',
            '<span id="a" aria-labelledby="a">Play</span>'
            '<button aria-labelledby="a"></button>',
            '<button id="a" aria-labelledby="a"></button>',
        ]:
            with self.subTest(source=source):
                self.check(source, "indeterminate")

    def test_content_uncertainty(self):
        for source in [
            '<button>{{ action }}</button>',
            '<button><span class="label">Play</span></button>',
            '<button><svg></svg></button>',
            '<button aria-label="One" aria-label="Two"></button>',
            '<button>Play &unknown;</button>',
            '<button>Play<!-- comment -->audio</button>',
            '<button><span>Play</button>',
        ]:
            with self.subTest(source=source):
                self.check(source, "indeterminate")

    def test_images_and_hidden_content(self):
        self.check(
            '<button><img alt="Play" src="play.png"></button>',
            "present", "Play",
        )
        self.check(
            '<button><img alt="" src="icon.png"></button>',
            "absent",
        )
        self.check(
            '<button><span aria-hidden="true">Play</span></button>',
            "absent",
        )
        self.check(
            '<button><img src="icon.png"></button>',
            "indeterminate",
        )

    def test_links(self):
        result = self.results('<a href="/help">Help</a>')[0]
        self.assertEqual(result.rule_id, "CBPUT-HTML002")
        self.assertEqual(result.evidence.name, "Help")
        self.check('<a href="/help"></a>', "absent")
        self.assertEqual(self.results("<a>Text</a>"), ())

    def test_native_labels(self):
        self.check(
            '<label for="email">Email address</label>'
            '<input id="email" type="email">',
            "present", "Email address",
        )
        self.check(
            '<label>Remember me <input type="checkbox"></label>',
            "present", "Remember me",
        )
        self.check(
            '<label for="choice">Choice</label>'
            '<select id="choice"><option>A</option></select>',
            "present", "Choice",
        )
        self.check(
            '<label for="x">First</label>'
            '<label for="x">Second</label>'
            '<input id="x">',
            "present", "First Second",
        )

    def test_form_value_boundaries(self):
        for source, state, name in [
            ('<input type="text">', "absent", None),
            ('<input type="checkbox">', "absent", None),
            (
                '<select><option>One</option></select>',
                "absent", None,
            ),
            (
                "<textarea>Initial value</textarea>",
                "absent", None,
            ),
            ('<input type="submit">', "present", None),
            ('<input type="reset">', "present", None),
            (
                '<input type="button" value="Play">',
                "present", "Play",
            ),
            ('<input type="button">', "absent", None),
            (
                '<input type="image" alt="Search">',
                "present", "Search",
            ),
            (
                '<input placeholder="Email">',
                "indeterminate", None,
            ),
        ]:
            with self.subTest(source=source):
                self.check(source, state, name)

    def test_excluded_controls(self):
        for source in [
            '<input type="hidden">',
            '<button hidden>Play</button>',
            '<div aria-hidden="true"><button>Play</button></div>',
            '<template><button>Play</button></template>',
        ]:
            with self.subTest(source=source):
                self.assertEqual(self.results(source), ())

    def test_document_local_and_nested_controls(self):
        self.check(
            '<button aria-labelledby="elsewhere"></button>',
            "indeterminate",
        )
        results = self.results(
            "<button><button>Play</button></button>"
        )
        self.assertEqual(len(results), 2)
        self.assertTrue(
            all(r.evidence.state == "indeterminate"
                for r in results)
        )
