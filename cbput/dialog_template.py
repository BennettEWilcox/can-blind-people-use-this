"""Trace a bounded shared template with direct, literal callers."""

import ast
from dataclasses import dataclass


@dataclass(frozen=True)
class TemplateInstance:
    value: str
    caller_line: int
    markup: str
    uses_fallback: bool


@dataclass(frozen=True)
class SharedDialogTemplate:
    parameter: str
    return_line: int
    instances: tuple[TemplateInstance, ...]


def trace_shared_template(tree, forwarding_line):
    """Resolve local direct calls to one simple context-dependent HTML return.

    Unknown call sites, aliases, complex branches and external entry points are outside
    this closed subset. This trace is source evidence, independent of rendering.
    """
    definitions = [
        node for node in tree.body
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
    parents = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
    # Any same-name binding or string reflection makes the entry points uncertain.
    for node in ast.walk(tree):
        if node is definition:
            continue
        if (isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                and node.name == definition.name
                or isinstance(node, ast.arg) and node.arg == definition.name
                or isinstance(node, ast.alias) and (node.asname or node.name.split('.')[0]) == definition.name
                or isinstance(node, ast.Constant) and node.value == definition.name
                or isinstance(node, ast.Attribute) and node.attr == definition.name
                or isinstance(node, (ast.ExceptHandler, ast.MatchAs, ast.MatchStar)) and node.name == definition.name
                or isinstance(node, ast.MatchMapping) and node.rest == definition.name):
            return None
    instances = []
    for node, parent in parents.items():
        if not isinstance(node, ast.Name) or node.id != definition.name:
            continue
        if (not isinstance(node.ctx, ast.Load) or not isinstance(parent, ast.Call)
                or parent.func is not node or len(parent.args) != 1 or parent.keywords
                or not isinstance(parent.args[0], ast.Constant)
                or not isinstance(parent.args[0].value, str)):
            return None
        value = parent.args[0].value
        uses_fallback = value not in branches
        markup = branches.get(value)
        if uses_fallback:
            markup = "".join(part.value if isinstance(part, ast.Constant) else value for part in parts)
        instances.append(TemplateInstance(value, parent.lineno, markup, uses_fallback))
    if len({instance.value for instance in instances}) < 2:
        return None
    return SharedDialogTemplate(parameter, body.lineno, tuple(sorted(instances, key=lambda item: item.caller_line)))
