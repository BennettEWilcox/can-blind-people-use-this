"""Bounded source observations for callback bodies and local helper calls."""

import ast
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class BodyEffect:
    kind: Literal["return", "mutation", "binding", "call"]
    line: int
    expression: str
    status: Literal["established", "conditional", "unresolved"]
    guards: tuple[str, ...] = ()
    via: tuple[int, ...] = ()
    arguments: tuple[tuple[str, str], ...] = ()
    target: str = ""


_UNKNOWN = object()
_MAX_OBSERVATIONS = 512
_MAX_DEPTH = 12


def _known(node, values):
    if isinstance(node, ast.Constant) and type(node.value) in (str, int, bool, type(None)):
        return node.value
    return values.get(node.id, _UNKNOWN) if isinstance(node, ast.Name) else _UNKNOWN


def _truth(node, values):
    if not isinstance(node, ast.Compare) or len(node.ops) != 1:
        return None
    left, right = _known(node.left, values), _known(node.comparators[0], values)
    if left is _UNKNOWN or right is _UNKNOWN:
        return None
    op = node.ops[0]
    if isinstance(op, (ast.Is, ast.IsNot)) and right is None:
        return (left is None) == isinstance(op, ast.Is)
    if isinstance(op, (ast.Eq, ast.NotEq)):
        return (left == right) == isinstance(op, ast.Eq)
    return None


class _Trace:
    def __init__(self, bindings):
        self.bindings = bindings
        self.effects = []
        self.notes = []

    def emit(self, kind, node, expression, guards, via, *, unresolved=False, arguments=(), target=""):
        if len(self.effects) < _MAX_OBSERVATIONS:
            status = "unresolved" if unresolved else "conditional" if guards else "established"
            self.effects.append(BodyEffect(
                kind, node.lineno, expression, status, guards, via, arguments, target,
            ))
        else:
            self.limit()

    def limit(self):
        note = "Callback body observation limit reached."
        if note not in self.notes:
            self.notes.append(note)

    def expressions(self, node, values, guards, via, active, depth):
        if node is None or len(self.effects) >= _MAX_OBSERVATIONS:
            return
        if depth >= _MAX_DEPTH:
            self.limit()
            return
        if isinstance(node, (ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            return
        if isinstance(node, (ast.IfExp, ast.BoolOp)):
            # Nested calls here have short-circuit or branch-dependent reach.
            guards += (f"Expression at line {node.lineno} can short-circuit.",)
        for child in ast.iter_child_nodes(node):
            self.expressions(child, values, guards, via, active, depth + 1)
        if not isinstance(node, ast.Call):
            return
        definition = self.bindings.identity(node.func)
        if not isinstance(definition, ast.FunctionDef):
            self.emit("call", node, ast.unparse(node), guards, via, unresolved=True)
            return
        args = definition.args
        parameters = args.posonlyargs + args.args
        if (definition in active or definition.decorator_list or node.keywords
                or args.vararg or args.kwarg or args.kwonlyargs or len(node.args) != len(parameters)
                or any(isinstance(arg, ast.Starred) for arg in node.args)):
            self.emit("call", node, ast.unparse(node), guards, via, unresolved=True)
            return
        arguments = tuple((param.arg, ast.unparse(arg)) for param, arg in zip(parameters, node.args))
        self.emit("call", node, ast.unparse(node), guards, via, arguments=arguments)
        bound = {param.arg: _known(arg, values) for param, arg in zip(parameters, node.args)}
        self.body(definition.body, bound, guards, via + (node.lineno,), active + (definition,), depth + 1)

    def body(self, statements, values, guards, via, active, depth=0):
        if depth >= _MAX_DEPTH or len(self.effects) >= _MAX_OBSERVATIONS:
            self.limit()
            return
        for statement in statements:
            if len(self.effects) >= _MAX_OBSERVATIONS:
                self.limit()
                return
            if isinstance(statement, ast.If):
                self.expressions(statement.test, values, guards, via, active, depth + 1)
                truth = _truth(statement.test, values)
                if truth is not None:
                    known_branch = statement.body if truth else statement.orelse
                    if self.body(known_branch, values, guards, via, active, depth + 1):
                        return True
                    continue
                test = ast.unparse(statement.test)
                exits = [
                    self.body(branch, values.copy(), guards + (f"{test} is {outcome} at line {statement.lineno}",),
                              via, active, depth + 1)
                    for branch, outcome in ((statement.body, True), (statement.orelse, False))
                ]
                # Branch writes can invalidate all previously known local values.
                values.clear()
                if all(exits):
                    return True
                if any(exits):
                    guards += (f"Control continues after the branch at line {statement.lineno}.",)
            elif isinstance(statement, ast.Return):
                self.expressions(statement.value, values, guards, via, active, depth + 1)
                result = ast.unparse(statement.value) if statement.value is not None else "None"
                self.emit("return", statement, result, guards, via)
                return True
            elif isinstance(statement, ast.Assign):
                self.expressions(statement.value, values, guards, via, active, depth + 1)
                value = _known(statement.value, values)
                for target in statement.targets:
                    if isinstance(target, ast.Name):
                        values[target.id] = value
                        self.emit("binding", statement, ast.unparse(statement.value), guards, via, target=target.id)
                    elif isinstance(target, (ast.Attribute, ast.Subscript)):
                        self.emit("mutation", statement, ast.unparse(statement), guards, via,
                                  target=ast.unparse(target))
                    else:
                        values.clear()
            elif isinstance(statement, ast.Expr):
                self.expressions(statement.value, values, guards, via, active, depth + 1)
            elif isinstance(statement, ast.Pass):
                continue
            elif isinstance(statement, ast.Raise):
                self.expressions(statement.exc, values, guards, via, active, depth + 1)
                return True
            else:
                if isinstance(statement, (ast.Try, ast.TryStar, ast.For, ast.While, ast.With)):
                    guard = guards + (f"Unmodeled {type(statement).__name__} path at line {statement.lineno}.",)
                    initial = values.copy() if isinstance(statement, (ast.Try, ast.TryStar)) else {}
                    self.body(statement.body, initial, guard, via, active, depth + 1)
                    blocks = []
                    blocks.extend(getattr(statement, field, ()) for field in ("orelse", "finalbody"))
                    blocks.extend(handler.body for handler in getattr(statement, "handlers", ()))
                    for block in blocks:
                        self.body(block, {}, guard, via, active, depth + 1)
                self.notes.append(f"Control flow or effects at line {statement.lineno} are only partially modeled.")
                values.clear()
                guards += (f"Control continues after unsupported syntax at line {statement.lineno}.",)
        return False


def trace_callback_body(definition, bindings, values, *, guards=()):
    """Describe source behavior without invoking target code."""
    trace = _Trace(bindings)
    if isinstance(definition, ast.Lambda):
        trace.expressions(definition.body, values, guards, (), (definition,), 0)
        trace.emit("return", definition, ast.unparse(definition.body), guards, ())
    else:
        trace.body(definition.body, values.copy(), guards, (), (definition,))
    return tuple(trace.effects), tuple(dict.fromkeys(trace.notes))
