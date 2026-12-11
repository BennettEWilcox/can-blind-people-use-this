import ast
import unittest

from cbput.dialog_template import trace_shared_template
from cbput.template_arguments import trace_template_arguments


_NESTED = '''\
def build():
    def _action(mode):
        if mode == "help":
            return '<button aria-label="Close help">×</button>'
        return f"""
        <div onclick="document.querySelector('#event_{mode}_dismiss').click()">✖</div>
        """

    def _wrapper(context):
        selected = context
        return f"<section>{_action(selected)}</section>"

    def _upper(key):
        return _wrapper(key)

    archive_mode = "archive"
    alias = archive_mode
    archive = _upper(alias)
    help_panel = _upper("help")
    return archive, help_panel
'''


class TemplateArgumentTests(unittest.TestCase):
    def trace(self, source):
        line = next(i for i, line in enumerate(source.splitlines(), 1) if "onclick" in line)
        return trace_shared_template(ast.parse(source), line)

    def test_nested_calls_and_indirect_literals_preserve_provenance(self):
        trace = self.trace(_NESTED)
        self.assertIsNotNone(trace)
        archive, help_panel = trace.instances
        self.assertTrue(archive.uses_fallback)
        self.assertIn("#event_archive_dismiss", archive.markup)
        self.assertFalse(help_panel.uses_fallback)
        self.assertEqual(help_panel.markup, '<button aria-label="Close help">×</button>')
        self.assertEqual([step.kind for step in archive.provenance],
                         ["call", "assignment", "parameter", "call", "parameter",
                          "call", "assignment", "assignment", "literal"])
        self.assertEqual(archive.provenance[-1].line, 16)

    def test_conflicting_assignment_and_unknown_caller_abstain(self):
        changes = [
            _NESTED.replace("    alias = archive_mode", '    if uncertain:\n        archive_mode = "other"\n    alias = archive_mode'),
            _NESTED.replace('_upper("help")', '_upper(runtime_context)'),
            _NESTED.replace('        selected = context', '        selected = resolve(context)'),
        ]
        for source in changes:
            with self.subTest(source=source):
                self.assertIsNone(self.trace(source))

    def test_recursive_wrapper_abstains(self):
        tree = ast.parse("""\
def _action(mode):
    return _wrapper(mode)

def _wrapper(context):
    return _action(context)

archive = _action("archive")
""")
        self.assertIsNone(trace_template_arguments(tree, tree.body[0]))

    def test_interprocedural_budget_abstains(self):
        wrappers = "\n".join(
            f"    def _hop{number}(parameter):\n        return {callee}(parameter)"
            for number, callee in enumerate(["_upper", *(f"_hop{i}" for i in range(12))])
        )
        source = _NESTED.replace('    archive_mode = "archive"', wrappers + '\n    archive_mode = "archive"')
        self.assertIsNone(self.trace(source.replace('_upper(alias)', '_hop12(alias)')))

    def test_multi_argument_wrappers_track_only_the_selected_slot(self):
        source = _NESTED.replace('_action(mode)', '_action(message, mode)').replace(
            '_wrapper(context)', '_wrapper(context, caption)',
        ).replace('_action(selected)', '_action(caption, selected)').replace(
            '_wrapper(key)', '_wrapper(key, "unused")',
        )
        trace = self.trace(source)
        self.assertIsNotNone(trace)
        self.assertEqual([instance.value for instance in trace.instances], ["archive", "help"])
        self.assertIsNone(self.trace(source.replace('_wrapper(key, "unused")', '_wrapper(key, pending())')))
