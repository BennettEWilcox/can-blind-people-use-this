"""Resolve string arguments across a bounded graph of direct template calls."""

import ast
from dataclasses import dataclass

_MAX_DEPTH = 12
_MAX_STEPS = 128
_MAX_NODES = 20000


@dataclass(frozen=True)
class ArgumentStep:
    kind: str
    line: int
    expression: str


@dataclass(frozen=True)
class TemplateArgument:
    value: str | None
    caller_line: int
    provenance: tuple[ArgumentStep, ...]


def template_parameters(function):
    args = function.args
    if (function.decorator_list or function.returns or not args.args
            or any(item.annotation for item in args.args) or args.posonlyargs or args.defaults
            or args.kwonlyargs or args.vararg or args.kwarg):
        return ()
    return tuple(item.arg for item in args.args)


def _shadowed(node, name):
    return (
        isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == name
        or isinstance(node, ast.arg) and node.arg == name
        or isinstance(node, ast.alias) and (node.asname or node.name.split(".")[0]) == name
        or isinstance(node, ast.Constant) and node.value == name
        or isinstance(node, ast.Attribute) and node.attr == name
        or isinstance(node, (ast.ExceptHandler, ast.MatchAs, ast.MatchStar)) and node.name == name
        or isinstance(node, ast.MatchMapping) and node.rest == name
    )


def trace_template_arguments(tree, target, parameter=None, *, record_state_reads=False):
    """Resolve direct call chains and retain source locations for every hop.

    Wrapper functions are private siblings with positional parameters and a
    terminal return. Track one selected argument without interpreting its
    siblings. Mutable reads can be recorded without resolving their values.
    """
    nodes = []
    for node in ast.walk(tree):
        nodes.append(node)
        if len(nodes) > _MAX_NODES:
            return None
    parents = {child: node for node in nodes for child in ast.iter_child_nodes(node)}
    host = parents.get(target)
    if not isinstance(host, (ast.Module, ast.FunctionDef)) or target not in host.body:
        return None
    parameters = template_parameters(target)
    if parameter is None and len(parameters) == 1:
        parameter, = parameters
    if parameter not in parameters:
        return None
    names = {}
    steps = _MAX_STEPS

    def calls(function):
        if function in names:
            return names[function]
        found = []
        for node in nodes:
            if node is not function and _shadowed(node, function.name):
                return None
            if not isinstance(node, ast.Name) or node.id != function.name:
                continue
            parent = parents.get(node)
            if (not isinstance(node.ctx, ast.Load) or not isinstance(parent, ast.Call)
                    or parent.func is not node or len(parent.args) != len(template_parameters(function))
                    or any(isinstance(arg, ast.Starred) for arg in parent.args) or parent.keywords):
                return None
            found.append(parent)
        names[function] = found
        return found

    def stable_assignment(name, body, use):
        matching = [node for node in nodes if isinstance(node, ast.Name)
                    and node.id == name and isinstance(node.ctx, (ast.Store, ast.Del))]
        if len(matching) != 1 or any(_shadowed(node, name) for node in nodes):
            return None
        assignment = parents[matching[0]]
        if (not isinstance(assignment, ast.Assign) or assignment not in body
                or len(assignment.targets) != 1 or assignment.lineno >= use.lineno):
            return None
        return assignment

    def wrapper_for(call):
        node = parents.get(call)
        if (isinstance(node, ast.FormattedValue) and node.conversion == -1
                and node.format_spec is None and isinstance(parents.get(node), ast.JoinedStr)):
            joined = parents[node]
            # Other interpolation could change or suppress the rendered result.
            if sum(isinstance(part, ast.FormattedValue) for part in joined.values) != 1:
                return None
            node = parents.get(joined)
        if not isinstance(node, ast.Return):
            return None
        function = parents.get(node)
        if (not isinstance(function, ast.FunctionDef) or parents.get(function) is not host
                or function.body[-1] is not node or not function.name.startswith("_")
                or not template_parameters(function)):
            return None
        known = set(template_parameters(function))
        for statement in function.body[:-1]:
            if (not isinstance(statement, ast.Assign) or len(statement.targets) != 1
                    or not isinstance(statement.targets[0], ast.Name)
                    or statement.targets[0].id in known):
                return None
            value = statement.value
            if not (isinstance(value, ast.Constant) and isinstance(value.value, str)
                    or isinstance(value, ast.Name) and value.id in known):
                return None
            known.add(statement.targets[0].id)
        return function

    def resolve(expression, call, chain, provenance, wrapper):
        nonlocal steps
        steps -= 1
        if steps < 0 or len(provenance) >= _MAX_DEPTH:
            return None
        if isinstance(expression, ast.Constant) and isinstance(expression.value, str):
            step = ArgumentStep("literal", expression.lineno, repr(expression.value))
            return [TemplateArgument(expression.value, call.lineno, provenance + (step,))]
        if (record_state_reads and isinstance(expression, ast.Subscript)
                and isinstance(expression.value, ast.Name)
                and isinstance(expression.slice, ast.Constant)
                and isinstance(expression.slice.value, str)):
            step = ArgumentStep("mutable read", expression.lineno, ast.unparse(expression))
            return [TemplateArgument(None, call.lineno, provenance + (step,))]
        if not isinstance(expression, ast.Name):
            return None
        if wrapper is not None and expression.id in template_parameters(wrapper):
            if any(isinstance(node, ast.Name) and node.id == expression.id
                   and isinstance(node.ctx, (ast.Store, ast.Del)) for node in ast.walk(wrapper)):
                return None
            step = ArgumentStep("parameter", expression.lineno, expression.id)
            return collect(wrapper, expression.id, chain, provenance + (step,))
        body = wrapper.body if wrapper is not None else host.body
        # At a root call, only a name bound in that lexical body is usable.
        if wrapper is None:
            scope = parents.get(call)
            while scope is not None and not isinstance(
                scope, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef,
                        ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
            ):
                scope = parents.get(scope)
            if scope is not host:
                return None
        assignment = stable_assignment(expression.id, body, expression)
        if assignment is None:
            return None
        step = ArgumentStep("assignment", assignment.lineno, expression.id)
        return resolve(assignment.value, call, chain, provenance + (step,), wrapper)

    def collect(function, tracked, chain, provenance):
        if function in chain or len(provenance) >= _MAX_DEPTH:
            return None
        sites = calls(function)
        if not sites:
            return None
        results = []
        for call in sites:
            slot = template_parameters(function).index(tracked)
            step = ArgumentStep("call", call.lineno, function.name)
            argument = call.args[slot]
            if any(not isinstance(other, (ast.Constant, ast.Name))
                   for index, other in enumerate(call.args) if index != slot):
                return None
            wrapper = wrapper_for(call)
            if wrapper is None:
                scope = parents.get(call)
                while scope is not None and not isinstance(
                    scope, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef,
                            ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
                ):
                    scope = parents.get(scope)
                if scope is not host or any(item.lineno >= call.lineno for item in chain + (function,)):
                    return None
            resolved = resolve(argument, call, chain + (function,), provenance + (step,), wrapper)
            if resolved is None:
                return None
            results.extend(resolved)
        return results

    return collect(target, parameter, (), ())
