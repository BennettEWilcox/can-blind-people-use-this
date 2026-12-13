import ast
from dataclasses import replace
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
import unittest

from cbput.analyzers.python import analyze_python
from cbput.dialog_proxy_correction import (
    VerifiedDialogForward, propose_dialog_button, propose_dialog_button_pair,
)
from cbput.source_edits import preview_edits


class DialogProxyCorrectionTests(unittest.TestCase):
    def setUp(self):
        self.source = Path(__file__).with_name("modal_proxy_source_fixture.txt").read_bytes()
        self.evidence = VerifiedDialogForward(
            sha256(self.source).hexdigest(), "archive_cancel", 7, 1, 1, 1, True
        )

    def propose(self, source, evidence, name="Cancel archive"):
        finding = analyze_python(ast.parse(source), Path("app.py"))[0]
        return propose_dialog_button(source, finding, evidence, approved_name=name)

    def test_generates_a_review_edit_preserving_exact_forwarding(self):
        result = self.propose(self.source, self.evidence)
        self.assertIsNotNone(result.edit, result.reason)
        updated = preview_edits(self.source, (result.edit,), file="app.py").decode()
        self.assertIn('<button type="button" aria-label="Cancel archive"', updated)
        self.assertIn("""onclick="document.querySelector('#archive_cancel').click()" """.strip(), updated)
        self.assertIn('<span aria-hidden="true">✖</span></button>', updated)
        self.assertIn("""<div class="action confirm" """.strip(), updated)

    def test_withholds_stale_or_incomplete_behavior_evidence(self):
        for evidence in (replace(self.evidence, matching_targets=2),
                         replace(self.evidence, matching_actions=2),
                         replace(self.evidence, observed_events=2),
                         replace(self.evidence, intended_outcome_verified=False),
                         replace(self.evidence, source_sha256="0" * 64)):
            with self.subTest(evidence=evidence):
                self.assertIsNone(self.propose(self.source, evidence).edit)

    def test_rejects_duplicate_source_targets(self):
        changed = self.source.replace(b'elem_id="archive_confirm"', b'elem_id="archive_cancel"')
        evidence = replace(self.evidence, source_sha256=sha256(changed).hexdigest())
        self.assertIsNone(self.propose(changed, evidence).edit)

    def test_withholds_a_dynamic_template_even_with_runtime_counts(self):
        changed = self.source.replace(
            b'dialog = gr.HTML', b"selector = f'#archive_{mode}_cancel'\n    dialog = gr.HTML",
        ).replace(b'gr.HTML("""', b'gr.HTML(f"""').replace(
            b"querySelector('#archive_cancel')", b"querySelector('{selector}')",
        ).replace(b'elem_id="archive_cancel"', b'elem_id="archive_example_cancel"')
        evidence = replace(self.evidence, source_sha256=sha256(changed).hexdigest(),
                           target="archive_example_cancel", source_line=8)
        result = self.propose(changed, evidence)
        self.assertIsNone(result.edit)
        self.assertIn("callers or the verified context", result.reason)


class DialogPairCorrectionTests(unittest.TestCase):
    def setUp(self):
        self.source = Path(__file__).with_name("modal_proxy_source_fixture.txt").read_bytes()

    def selections(self, source):
        findings = analyze_python(ast.parse(source), Path("app.py"))
        evidence = {target: VerifiedDialogForward(
            sha256(source).hexdigest(), target,
            next(i for i, line in enumerate(source.splitlines(), 1)
                 if b"querySelector('#" + target.encode() + b"')" in line),
            1, 1, 1, True,
        ) for target in ("archive_cancel", "archive_confirm")}
        return [(finding, evidence[finding.element_id],
                 "Cancel archive" if finding.element_id == "archive_cancel" else "Confirm archive")
                for finding in findings]

    def test_generates_both_named_native_actions_with_exact_forwarding(self):
        selections = self.selections(self.source)
        review = propose_dialog_button_pair(self.source, list(reversed(selections)))
        self.assertEqual(len(review.edits), 2, review.reason)
        updated = preview_edits(self.source, review.edits, file="app.py")
        self.assertIn(b'<button type="button" aria-label="Cancel archive"', updated)
        self.assertIn(b'<button type="button" aria-label="Confirm archive"', updated)
        for target in (b"archive_cancel", b"archive_confirm"):
            forwarding = b"querySelector('#" + target + b"').click()"
            self.assertEqual(updated.count(forwarding), self.source.count(forwarding))
        self.assertEqual(updated[updated.index(b"    cancel ="):],
                         self.source[self.source.index(b"    cancel ="):])

    def test_pair_uses_exact_byte_offsets_in_lf_crlf_and_mixed_sources(self):
        # The multibyte first glyph shifts the second action's byte position.
        lf = self.source.replace(b"\r\n", b"\n").rstrip(b"\n")
        crlf = lf.replace(b"\n", b"\r\n")
        mixed = crlf.replace(b'<div class="actions">\r\n', b'<div class="actions">\n')
        for source in (lf, crlf, mixed):
            with self.subTest(newlines=source.count(b"\r\n")):
                selections = self.selections(source)
                review = propose_dialog_button_pair(source, selections)
                self.assertEqual(len(review.edits), 2, review.reason)
                expected = source
                for edit in review.edits:
                    self.assertEqual(edit.start, source.index(edit.original))
                    self.assertEqual(edit.end, edit.start + len(edit.original))
                    self.assertEqual(edit.source_sha256, sha256(source).hexdigest())
                    expected = expected.replace(edit.original, edit.replacement, 1)
                changed = preview_edits(source, review.edits, file="app.py")
                self.assertEqual(changed, expected)
                self.assertFalse(changed.endswith(b"\n"))
                self.assertEqual(changed.count(b"\r\n"), source.count(b"\r\n"))
                finding, evidence, name = selections[0]
                self.assertFalse(propose_dialog_button_pair(
                    source, [(finding, replace(evidence, source_sha256=sha256(source + b" ").hexdigest()), name),
                             selections[1]]
                ).edits)

    def test_crlf_does_not_make_inert_html_eligible(self):
        source = self.source.replace(b"\r\n", b"\n").replace(
            b'<div class="actions">', b'<template><div class="actions">'
        ).replace(b'    """)', b'    </template>""")').replace(b"\n", b"\r\n")
        review = propose_dialog_button_pair(source, self.selections(source))
        self.assertFalse(review.edits)

    def test_generated_actions_parse_as_buttons_with_hidden_glyph_children(self):
        class Elements(HTMLParser):
            def __init__(self):
                super().__init__()
                self.tags = []

            def handle_starttag(self, tag, attrs):
                self.tags.append((tag, dict(attrs)))

            def handle_endtag(self, tag):
                self.tags.append((tag, None))

        review = propose_dialog_button_pair(self.source, self.selections(self.source))
        self.assertEqual(len(review.edits), 2, review.reason)
        for edit, target, action in zip(review.edits, ("archive_cancel", "archive_confirm"), ("Cancel", "Confirm")):
            parser = Elements()
            parser.feed(edit.replacement.decode("utf-8"))
            parser.close()
            self.assertEqual(parser.tags, [
                ("button", {"type": "button", "aria-label": f"{action} archive",
                            "class": f"action {action.lower()}",
                            "onclick": f"document.querySelector('#{target}').click()"}),
                ("span", {"aria-hidden": "true"}),
                ("span", None),
                ("button", None),
            ])

    def test_accepts_explicit_html_value_and_rejects_ambiguous_arguments(self):
        value = self.source.replace(b'dialog = gr.HTML("""', b'dialog = gr.HTML(value="""')
        self.assertNotEqual(value, self.source)
        review = propose_dialog_button_pair(value, self.selections(value))
        self.assertEqual(len(review.edits), 2, review.reason)
        for tail in (b', **kwargs)', b', value="duplicate")', b', "extra positional")'):
            with self.subTest(tail=tail):
                source = self.source.replace(b'    """)', b'    """' + tail, 1)
                self.assertNotEqual(source, self.source)
                self.assertEqual(propose_dialog_button_pair(source, self.selections(source)).edits, ())

    def test_withholds_pair_in_comment_or_inert_element(self):
        for opening, closing in (
            (b"<!--", b"-->"),
            (b"<template>", b"</template>"),
            (b"<textarea>", b"</textarea>"),
            (b"<script>", b"</script>"),
        ):
            with self.subTest(opening=opening):
                source = self.source.replace(
                    b'        <div class="actions">', b'        ' + opening + b'<div class="actions">',
                ).replace(b'    """)', b'    ' + closing + b'""")', 1)
                result = propose_dialog_button_pair(source, self.selections(source))
                self.assertEqual(result.edits, (), result.reason)

    def test_withholds_entire_pair_if_one_action_is_unverified(self):
        first, (finding, evidence, name) = self.selections(self.source)
        self.assertEqual(propose_dialog_button_pair(
            self.source, (first, (finding, replace(evidence, observed_events=2), name)),
        ).edits, ())
        self.assertEqual(propose_dialog_button_pair(
            self.source, (first, (finding, evidence, first[2].upper())),
        ).edits, ())

    def test_withholds_separate_containers_additional_content_and_unbound_callback(self):
        for changed in (
            self.source.replace(b'          <div class="action confirm"', b'        </div><div>\n          <div class="action confirm"'),
            self.source.replace(b'          <div class="action confirm"', b'          <button>Help</button>\n          <div class="action confirm"'),
            self.source.replace(b'confirm.click(archive, inputs=mode, outputs=dialog)', b'confirm.click(unknown, inputs=mode, outputs=dialog)'),
        ):
            with self.subTest(source=changed):
                result = propose_dialog_button_pair(changed, self.selections(changed))
                self.assertEqual(result.edits, (), result.reason)


class SharedDialogCorrectionTests(unittest.TestCase):
    propose = DialogProxyCorrectionTests.propose

    def setUp(self):
        self.source = Path(__file__).with_name("dialog_template_fixture.txt").read_bytes()
        self.evidence = VerifiedDialogForward(
            sha256(self.source).hexdigest(), "event_archive_dismiss", 9, 1, 1, 1, True, "archive"
        )

    def test_generates_only_for_verified_context_and_preserves_other_instances(self):
        result = self.propose(self.source, self.evidence)
        self.assertIsNotNone(result.edit, result.reason)
        updated = preview_edits(self.source, (result.edit,), file="app.py")
        # Execute only the closed, synthetic template function, never target app code.
        def renders(source):
            definition = next(node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef))
            namespace = {}
            exec(compile(ast.Module(body=[definition], type_ignores=[]), "fixture", "exec"), namespace)
            return [namespace["_actions"](key) for key in ("archive", "preview", "help", "other")]
        before, after = renders(self.source), renders(updated)
        self.assertEqual(before[1:], after[1:])
        self.assertIn('<button type="button" aria-label="Cancel archive"', after[0])
        self.assertIn("'#event_archive_dismiss'", after[0])

    def test_dynamic_caller_blocks_specialization(self):
        changed = self.source.replace(b'_actions("preview")', b'_actions(dynamic)')
        evidence = replace(self.evidence, source_sha256=sha256(changed).hexdigest())
        self.assertIsNone(self.propose(changed, evidence).edit)

    def test_conflicting_context_or_unverified_effect_blocks_specialization(self):
        for evidence in (replace(self.evidence, template_context="preview"),
                         replace(self.evidence, intended_outcome_verified=False)):
            with self.subTest(evidence=evidence):
                self.assertIsNone(self.propose(self.source, evidence).edit)

    def test_alias_or_repeated_selected_caller_blocks_specialization(self):
        for suffix in (b"\nalias = _actions\n", b'\nextra = gr.HTML(_actions("archive"))\n'):
            with self.subTest(suffix=suffix):
                changed = self.source + suffix
                evidence = replace(self.evidence, source_sha256=sha256(changed).hexdigest())
                self.assertIsNone(self.propose(changed, evidence).edit)

    def test_literal_forwarding_inside_function_requires_context_review(self):
        changed = self.source.replace(b"#event_{context}_dismiss", b"#event_archive_dismiss")
        evidence = replace(self.evidence, source_sha256=sha256(changed).hexdigest(), template_context=None)
        result = self.propose(changed, evidence)
        self.assertIsNone(result.edit)
        self.assertIn("inside a function", result.reason)

    def test_generates_through_wrapper_and_preserves_adequate_branch(self):
        changed = self.source.replace(b'archive = gr.HTML(_actions("archive"))', b'''
def _wrapper(context):
    value = context
    return f"<section>{_actions(value)}</section>"

selected = "archive"
archive = gr.HTML(_wrapper(selected))''').replace(
            b'preview = gr.HTML(_actions("preview"))', b'preview = gr.HTML(_wrapper("preview"))',
        ).replace(b'help_panel = gr.HTML(_actions("help"))', b'help_panel = gr.HTML(_wrapper("help"))')
        evidence = replace(self.evidence, source_sha256=sha256(changed).hexdigest())
        review = self.propose(changed, evidence)
        self.assertIsNotNone(review.edit, review.reason)
        updated = preview_edits(changed, (review.edit,), file="app.py")

        def render(source):
            definitions = [node for node in ast.parse(source).body
                           if isinstance(node, ast.FunctionDef) and node.name.startswith("_")]
            namespace = {}
            exec(compile(ast.Module(body=definitions, type_ignores=[]), "fixture", "exec"), namespace)
            return [namespace["_wrapper"](value) for value in ("archive", "preview", "help")]

        original, corrected = render(changed), render(updated)
        self.assertIn('aria-label="Cancel archive"', corrected[0])
        self.assertEqual(original[1:], corrected[1:])

    def test_generates_for_selected_slot_in_multi_argument_template(self):
        changed = self.source.replace(b'_actions(context)', b'_actions(caption, context)').replace(
            b'_actions("archive")', b'_actions("ignored", "archive")',
        ).replace(b'_actions("preview")', b'_actions("other", "preview")').replace(
            b'_actions("help")', b'_actions("reference", "help")',
        )
        evidence = replace(self.evidence, source_sha256=sha256(changed).hexdigest())
        result = self.propose(changed, evidence)
        self.assertIsNotNone(result.edit, result.reason)
        self.assertIn(b"if context == 'archive':", result.edit.replacement)
        self.assertNotIn(b"ignored", result.edit.replacement)


class SharedDialogPairCorrectionTests(unittest.TestCase):
    def setUp(self):
        fixture = Path(__file__).with_name("dialog_template_fixture.txt").read_bytes()
        self.source = fixture.replace(
            b'    </div>',
            b'      <div class="accept" onclick="document.querySelector(\'#event_{context}_accept\').click()">\xe2\x9c\x94</div>\n'
            b'    </div>',
        ) + b'''
archive_accept = gr.Button("->", elem_id="event_archive_accept")
archive_accept.click(dismiss_archive, outputs=archive)
'''

    def proposed(self, source, *, other_context="archive", count=1):
        findings = {finding.element_id: finding for finding in analyze_python(ast.parse(source), Path("app.py"))}
        lines = source.splitlines()
        pairs = []
        for suffix, context, name, events in (
            ("dismiss", "archive", "Cancel archive", 1),
            ("accept", other_context, "Confirm archive", count),
        ):
            target = f"event_archive_{suffix}"
            line, = (index for index, value in enumerate(lines, 1)
                     if f"#event_{{context}}_{suffix}".encode() in value)
            evidence = VerifiedDialogForward(sha256(source).hexdigest(), target, line, 1, 1, events, True, context)
            pairs.append((findings[target], evidence, name))
        return propose_dialog_button_pair(source, pairs)

    def test_combines_verified_actions_in_one_context_guard(self):
        review = self.proposed(self.source)
        self.assertEqual(len(review.edits), 1, review.reason)
        updated = preview_edits(self.source, review.edits, file="app.py")

        def render(source):
            definition = next(node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef))
            namespace = {}
            exec(compile(ast.Module(body=[definition], type_ignores=[]), "synthetic template", "exec"), namespace)
            return [namespace["_actions"](value) for value in ("archive", "preview", "help", "unknown")]

        before, after = render(self.source), render(updated)
        self.assertEqual(after[1:], before[1:])
        self.assertIn('aria-label="Cancel archive"', after[0])
        self.assertIn('aria-label="Confirm archive"', after[0])
        for target in ("event_archive_dismiss", "event_archive_accept"):
            self.assertEqual(after[0].count(target), before[0].count(target))

    def test_shared_guard_preserves_raw_line_endings_and_unrelated_source(self):
        lf = self.source.replace(b"\r\n", b"\n").rstrip(b"\n")
        crlf = lf.replace(b"\n", b"\r\n")
        for source, newline in ((lf, b"\n"), (crlf, b"\r\n")):
            with self.subTest(newline=newline):
                review = self.proposed(source)
                self.assertEqual(len(review.edits), 1, review.reason)
                edit, = review.edits
                self.assertEqual(edit.start, source.index(b'    return f"""'))
                self.assertEqual(edit.start, edit.end)
                self.assertEqual(edit.source_sha256, sha256(source).hexdigest())
                self.assertEqual(edit.replacement.count(newline), 2)
                self.assertNotIn(b"\n", edit.replacement.replace(newline, b""))
                changed = preview_edits(source, review.edits, file="app.py")
                self.assertEqual(changed, source[:edit.start] + edit.replacement + source[edit.start:])
                self.assertFalse(changed.endswith(b"\n"))

    def test_withholds_pair_with_distinct_context_missing_evidence_or_unknown_caller(self):
        self.assertFalse(self.proposed(self.source, other_context="preview").edits)
        self.assertFalse(self.proposed(self.source, count=0).edits)
        changed = self.source + b'\nother = gr.HTML(_actions(unverified_state))\n'
        self.assertFalse(self.proposed(changed).edits)

    def test_withholds_pair_if_selected_actions_do_not_share_container(self):
        changed = self.source.replace(b'      <div class="accept"', b'    </div><div>\n      <div class="accept"')
        self.assertFalse(self.proposed(changed).edits)

    def test_withholds_specialized_pair_inside_inert_template(self):
        start = b'    <div class="actions">'
        self.assertIn(start, self.source)
        changed = self.source.replace(start, b'    <template>' + start)
        changed = changed.replace(b'\n    </div>', b'\n    </div></template>')
        self.assertFalse(self.proposed(changed).edits)
