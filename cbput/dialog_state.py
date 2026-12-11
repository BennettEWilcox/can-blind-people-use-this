"""Bounded source evidence for a state write before a renderer call."""

import ast
from dataclasses import dataclass
from itertools import islice


_MAX_NODES = 20000
_MAX_PRECEDING_STATEMENTS = 12


@dataclass(frozen=True)
class StateAssignment:
    line: int
    expression: str
    value: str


def _subscript_key(node):
    if (isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
            and isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str)):
        return node.value.id, node.slice.value
    return None


def trace_state_assignment(tree, *, read_line, expression, caller_line):
    """Find a literal same-block write that reaches a direct renderer invocation.

    This models one lexical path. It does not establish state isolation from
    other execution, resolve aliases, or exhaust possible callers.
    """
    nodes = list(islice(ast.walk(tree), _MAX_NODES + 1))
    if len(nodes) > _MAX_NODES:
        return None
    parents = {child: parent for parent in nodes for child in ast.iter_child_nodes(parent)}
    reads = []
    for node in nodes:
        if (not isinstance(node, ast.Subscript) or not isinstance(node.ctx, ast.Load)
                or node.lineno != read_line or _subscript_key(node) is None
                or ast.unparse(node) != expression):
            continue
        call = parents.get(node)
        if (isinstance(call, ast.Call) and call.lineno == caller_line and node in call.args
                and isinstance(call.func, ast.Name) and not call.keywords
                and all(argument is node or isinstance(argument, (ast.Constant, ast.Name))
                        for argument in call.args)):
            reads.append((node, call))
    if len(reads) != 1:
        return None
    (read, call), = reads
    statement = parents.get(call)
    if not isinstance(statement, (ast.Assign, ast.Return, ast.Expr)) or statement.value is not call:
        return None
    if isinstance(statement, ast.Assign) and (
        len(statement.targets) != 1 or not isinstance(statement.targets[0], ast.Name)
    ):
        return None
    owner = parents[statement]
    for _, block in ast.iter_fields(owner):
        if isinstance(block, list) and statement in block:
            break
    else:
        return None
    receiver, key = _subscript_key(read)
    offset = block.index(statement)
    preceding = block[max(0, offset - _MAX_PRECEDING_STATEMENTS):offset]
    for previous in reversed(preceding):
        if not isinstance(previous, ast.Assign) or len(previous.targets) != 1:
            return None
        target, = previous.targets
        if _subscript_key(target) == (receiver, key):
            if isinstance(previous.value, ast.Constant) and isinstance(previous.value.value, str):
                return StateAssignment(previous.lineno, ast.unparse(target), previous.value.value)
            return None
        if (not isinstance(target, ast.Name) or target.id == receiver
                or not isinstance(previous.value, ast.Constant)):
            return None
    return None
