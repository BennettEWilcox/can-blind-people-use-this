"""Trace a bounded shared template with direct, literal callers."""

import ast
from dataclasses import dataclass

from cbput.template_arguments import ArgumentStep, trace_template_arguments


@dataclass(frozen=True)
class TemplateInstance:
    value: str
    caller_line: int
    markup: str
    uses_fallback: bool
    provenance: tuple[ArgumentStep, ...]


@dataclass(frozen=True)
class SharedDialogTemplate:
    parameter: str
    return_line: int
    instances: tuple[TemplateInstance, ...]


def trace_shared_template(tree, forwarding_line):
    """Resolve bounded local call paths to a context-dependent HTML return.

    Unknown call sites, aliases, complex branches and external entry points are outside
    this closed subset. This trace is source evidence, independent of rendering.
    """
    definitions = [
        node for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name.startswith("_")
        and isinstance(node.body[-1], ast.Return)
        and isinstance(node.body[-1].value, ast.JoinedStr)
        and node.body[-1].lineno < forwarding_line <= node.body[-1].end_lineno
    ]
    if len(definitions) != 1:
        return None
    definition, = definitions
    args = definition.args
    if (definition.decorator_list or definition.returns or len(args.args) != 1
            or args.args[0].annotation or args.posonlyargs or args.defaults
            or args.kwonlyargs or args.vararg or args.kwarg):
        return None
    parameter = args.args[0].arg
    body = definition.body[-1]
    branches = {}
    for branch in definition.body[:-1]:
        if (not isinstance(branch, ast.If) or branch.orelse or len(branch.body) != 1
                or not isinstance(branch.body[0], ast.Return)
                or not isinstance(branch.body[0].value, ast.Constant)
                or not isinstance(branch.body[0].value.value, str)):
            return None
        test = branch.test
        if (not isinstance(test, ast.Compare) or not isinstance(test.left, ast.Name)
                or test.left.id != parameter or len(test.ops) != 1
                or not isinstance(test.ops[0], ast.Eq)):
            return None
        value, = test.comparators
        if not isinstance(value, ast.Constant) or not isinstance(value.value, str) or value.value in branches:
            return None
        branches[value.value] = branch.body[0].value.value
    parts = body.value.values
    if not all(
        isinstance(part, ast.Constant) and isinstance(part.value, str)
        or isinstance(part, ast.FormattedValue) and isinstance(part.value, ast.Name)
        and part.value.id == parameter and part.conversion == -1 and part.format_spec is None
        for part in parts
    ):
        return None
    arguments = trace_template_arguments(tree, definition)
    if arguments is None:
        return None
    instances = []
    for argument in arguments:
        value = argument.value
        uses_fallback = value not in branches
        markup = branches.get(value)
        if uses_fallback:
            markup = "".join(part.value if isinstance(part, ast.Constant) else value for part in parts)
        instances.append(TemplateInstance(value, argument.caller_line, markup, uses_fallback,
                                          argument.provenance))
    if len({instance.value for instance in instances}) < 2:
        return None
    return SharedDialogTemplate(parameter, body.lineno, tuple(sorted(instances, key=lambda item: item.caller_line)))
