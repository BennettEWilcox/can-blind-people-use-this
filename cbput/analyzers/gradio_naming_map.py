"""Bounded source correlation for Gradio buttons and an existing ID map."""

import ast
import re
from hashlib import sha256

from cbput.analyzers.context import (
    ContextBindings, bound_javascript, callback_returns, component_sequence, event_calls,
    is_no_update_return, simple_call,
)
from cbput.analyzers.imports import ProjectImports
from cbput.analyzers.javascript import mapped_aria_input_indices
from cbput.correction_eligibility import eligible_label_node
from cbput.naming_ownership import NamingOwner, NamingOwnership


def inspect_naming_ownership(snapshot, selected):
    """Correlate one constructor and an existing map. This is source evidence only."""
    finding = selected.finding
    def response(kind, reason, **details):
        return NamingOwnership(kind, reason, finding.file, selected.source_sha256, **details)
    sources = {snapshot.root / item.file: item for item in snapshot.sources}
    path = snapshot.root / finding.file
    source = sources.get(path)
    if source is None or source.fingerprint != selected.source_sha256:
        return response(NamingOwner.UNRESOLVED, "Finding is not bound to the captured source.")
    if (finding.rule_id, finding.confidence, finding.remediation_status) != ("CBPUT-GR001", "high", "unresolved"):
        return response(NamingOwner.UNSUPPORTED, "The finding is outside the supported source scope.")
    trees = {file: ast.parse(item.content, filename=item.file) for file, item in sources.items()}
    tree = trees[path]
    imports = ProjectImports(snapshot.root, trees)
    framework = imports.framework_bindings(path, tree)
    direct, _ = eligible_label_node(tree, finding, framework)
    if direct is not None:
        return response(NamingOwner.DIRECT_LITERAL, "The existing literal-review workflow applies.")
    binding = ContextBindings(tree, framework)
    parents = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
    matches = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
               and (node.lineno, node.col_offset + 1) == (finding.line, finding.column)]
    if len(matches) != 1:
        return response(NamingOwner.UNRESOLVED, "Constructor location is ambiguous.")
    call, = matches
    if not isinstance(call.func, ast.Attribute) or call.func.attr != "Button":
        return response(NamingOwner.UNSUPPORTED, "The constructor is outside the supported Gradio shape.")
    proof = imports.framework_module_proof(path, call.func.value)
    if proof is None:
        return response(NamingOwner.UNRESOLVED, "Gradio module provenance is unresolved.")
    control = _unique_slot_family(tree, parents, call, binding)
    if control is None:
        return response(NamingOwner.UNRESOLVED, "The repeated control IDs or click registration are ambiguous.")
    ids, prefix, range_node, callback_line = control
    wiring = _map_wiring(tree, parents, binding)
    if wiring is None:
        return response(NamingOwner.UNRESOLVED, "A unique source map and registered name writer were not established.")
    mapping, script, writer_lines = wiring
    keys = {}
    table_bindings = set()
    ranges = []
    if not _collect_entries(mapping, binding, keys, table_bindings, ranges) or len(table_bindings) != 1:
        return response(NamingOwner.UNSUPPORTED, "The map keys or locale table fall outside the bounded pattern.")
    _, table_name = next(iter(table_bindings))
    if ranges and not any(_same_range(range_node, other, binding) for other in ranges):
        return response(NamingOwner.UNRESOLVED, "The repeated map keys use a different range.")
    if isinstance(range_node.args[0], ast.Name) and not ranges:
        return response(NamingOwner.UNRESOLVED, "The locale writer has no matching bound range in scope.")
    if any(element in keys for element in ids):
        return response(NamingOwner.UNRESOLVED, "At least one affected element has a preexisting map entry.")
    lines = source.content.splitlines(keepends=True)
    start = sum(map(len, lines[:mapping.lineno - 1])) + mapping.col_offset
    end = sum(map(len, lines[:mapping.end_lineno - 1])) + mapping.end_col_offset
    return response(
        NamingOwner.EXISTING_MAP,
        "An existing map is connected to a recognized native-button name writer. Exclusive ownership "
        "and functional adequacy still require independent evidence.",
        element_ids=ids, id_prefix=prefix, range_expression=ast.unparse(range_node), map_span=(start, end), existing_keys=tuple(sorted(set(keys.values()))),
        locale_table=table_name, callback_line=callback_line, writer_lines=writer_lines, writer_sha256=sha256(script.encode()).hexdigest(),
        read_files=tuple(item.file for item in snapshot.sources),
    )


def _range_size(node, binding):
    if not simple_call(node, "range", binding):
        return None
    bound, = node.args
    if isinstance(bound, ast.Name):
        bound = binding.value(bound)
    if isinstance(bound, ast.Constant) and type(bound.value) is int and 1 <= bound.value <= 256:
        return bound.value
    return None


def _formatted_values(expression, slot, values):
    if not isinstance(expression, ast.JoinedStr) or len(expression.values) != 2:
        return None
    prefix, tail = expression.values
    if not (isinstance(prefix, ast.Constant) and isinstance(prefix.value, str) and prefix.value
            and isinstance(tail, ast.FormattedValue) and isinstance(tail.value, ast.Name)
            and tail.value.id == slot and tail.conversion == -1 and tail.format_spec is None):
        return None
    return tuple(f"{prefix.value}{value}" for value in values)


def _enclosing_loop(node, parents):
    while node in parents:
        node = parents[node]
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)):
            return None
        if isinstance(node, ast.For):
            return node
    return None


def _unique_slot_family(tree, parents, call, binding):
    declaration = parents.get(call)
    if not (isinstance(declaration, ast.Assign) and len(declaration.targets) == 1
            and isinstance(declaration.targets[0], ast.Name)):
        return None
    target, = declaration.targets
    loop = _enclosing_loop(call, parents)
    if loop is None or loop.orelse or not isinstance(loop.target, ast.Name):
        return None
    if any(isinstance(node, ast.Name) and node.id == loop.target.id
           and isinstance(node.ctx, (ast.Store, ast.Del)) and node is not loop.target
           for node in ast.walk(loop)):
        return None
    identifiers = [kw.value for kw in call.keywords if kw.arg == "elem_id"]
    size = _range_size(loop.iter, binding)
    if len(identifiers) != 1 or size is None:
        return None
    ids = _formatted_values(identifiers[0], loop.target.id, range(size))
    if ids is None:
        return None
    for node in ast.walk(tree):
        if not isinstance(node, ast.keyword) or node.arg != "elem_id" or node.value is identifiers[0]:
            continue
        if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            other = (node.value.value,)
        else:
            other_loop = _enclosing_loop(node, parents)
            if other_loop is None or not isinstance(other_loop.target, ast.Name):
                return None
            other_size = _range_size(other_loop.iter, binding)
            other = None if other_size is None else _formatted_values(node.value, other_loop.target.id, range(other_size))
        if other is None or set(ids).intersection(other):
            return None
    clicks = [
        (node, keywords) for node, keywords in event_calls(tree)
        if binding.identity(node.func.value) is target
    ]
    if len(clicks) != 1 or clicks[0][0].func.attr != "click":
        return None
    event, keywords = clicks[0]
    callback = keywords.get("fn")
    if isinstance(callback, ast.Lambda):
        body = callback.body
        if not isinstance(body, ast.Call) or not isinstance(body.func, ast.Name):
            return None
        callback = body.func
    definition = binding.identity(callback)
    if (not isinstance(definition, ast.FunctionDef) or definition.decorator_list
            or _enclosing_loop(event, parents) is not loop):
        return None
    prefix = identifiers[0].values[0].value
    if re.fullmatch(r"[A-Za-z0-9_-]+", prefix) is None:
        return None
    return ids, prefix, loop.iter, definition.lineno


def _map_wiring(tree, parents, binding):
    candidates = []
    for line, script, inputs in bound_javascript(tree, binding):
        for index in mapped_aria_input_indices(script):
            if index >= len(inputs) or inputs[index] is None or inputs.count(inputs[index]) != 1:
                return None
            candidates.append((inputs[index], script, line))
    if not candidates:
        return None
    component, script, _ = candidates[0]
    if any(item is not component or text != script for item, text, _ in candidates):
        return None
    if not _component_references_are_bounded(tree, parents, binding, component):
        return None
    constructor = binding.values.get(component)
    if not _gradio_call(constructor, "JSON", binding) or constructor.args:
        return None
    if any(kw.arg not in {"elem_id", "visible", "label", "show_label"} for kw in constructor.keywords):
        return None

    producers = []
    for event, keywords in event_calls(tree):
        outputs = component_sequence(keywords.get("outputs"), binding)
        if not outputs or component not in outputs:
            continue
        names = [item.arg for item in event.keywords]
        if None in names or len(names) != len(set(names)):
            return None
        callback = binding.identity(keywords.get("fn"))
        if not isinstance(callback, ast.FunctionDef) or callback.decorator_list or outputs.count(component) != 1:
            return None
        returns = [value for value in callback_returns(callback)
                   if not is_no_update_return(value, outputs, binding)]
        if (len(returns) != 1 or not isinstance(returns[0], (ast.Tuple, ast.List))
                or len(returns[0].elts) != len(outputs)):
            return None
        update = returns[0].elts[outputs.index(component)]
        if not _gradio_call(update, "update", binding) or update.args or len(update.keywords) != 1:
            return None
        value, = update.keywords
        if value.arg != "value":
            return None
        producers.append(value.value)
    if not producers or any(value is not producers[0] for value in producers):
        return None
    return producers[0], script, tuple(sorted(line for _, _, line in candidates))



def _component_references_are_bounded(tree, parents, binding, component):
    for node in ast.walk(tree):
        if not isinstance(node, ast.Name) or not isinstance(node.ctx, ast.Load):
            continue
        if binding.identity(node) is not component:
            continue
        parent = parents.get(node)
        owner = parents.get(parent)
        if (isinstance(parent, ast.Attribute) and parent.value is node and parent.attr == "change"
                and isinstance(owner, ast.Call) and owner.func is parent):
            continue
        if not isinstance(parent, (ast.List, ast.Tuple)):
            return False
        if isinstance(owner, ast.keyword) and owner.arg in {"inputs", "outputs"}:
            continue
        if (not isinstance(owner, ast.Assign) or len(owner.targets) != 1
                or not isinstance(owner.targets[0], ast.Name)):
            return False
        target, = owner.targets
        if binding.value(target) is not parent:
            return False
        for use in ast.walk(tree):
            if not isinstance(use, ast.Name) or not isinstance(use.ctx, ast.Load):
                continue
            if binding.identity(use) is not target:
                continue
            context = parents.get(use)
            if isinstance(context, ast.keyword) and context.arg in {"inputs", "outputs"}:
                continue
            if simple_call(context, "len", binding) and context.args == [use]:
                continue
            return False
    return True

def _gradio_call(node, method, binding):
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == method
            and isinstance(node.func.value, ast.Name)
            and binding.index.resolve(node.func.value.id, node.func.value) == "gradio_module")


def _same_range(first, second, binding):
    left, right = first.args[0], second.args[0]
    if isinstance(left, ast.Name):
        return (isinstance(right, ast.Name) and right.id == left.id
                and binding.identity(left) is not None
                and binding.identity(left) is binding.identity(right))
    return isinstance(right, ast.Constant) and left.value == right.value


def _collect_entries(mapping, binding, keys, tables, ranges):
    if isinstance(mapping, ast.BinOp) and isinstance(mapping.op, ast.BitOr):
        return (_collect_entries(mapping.left, binding, keys, tables, ranges)
                and _collect_entries(mapping.right, binding, keys, tables, ranges))
    if not isinstance(mapping, ast.DictComp) or len(mapping.generators) != 1:
        return False
    generator, = mapping.generators
    if generator.ifs or generator.is_async or not isinstance(generator.target, ast.Name):
        return False
    if not isinstance(mapping.value, ast.Subscript) or not isinstance(mapping.value.value, ast.Name):
        return False
    table = binding.identity(mapping.value.value)
    if table is None:
        return False
    tables.add((table, mapping.value.value.id))

    size = _range_size(generator.iter, binding)
    if size is not None:
        ranges.append(generator.iter)
        ids = _formatted_values(mapping.key, generator.target.id, range(size))
        if ids is None or not isinstance(mapping.value.slice, ast.Constant) or not isinstance(mapping.value.slice.value, str):
            return False
        labels = (mapping.value.slice.value,) * len(ids)
    else:
        items = binding.value(generator.iter)
        if (not isinstance(items, (ast.List, ast.Tuple))
                or not all(isinstance(item, ast.Constant) and isinstance(item.value, str) for item in items.elts)
                or not isinstance(mapping.key, ast.Name) or mapping.key.id != generator.target.id):
            return False
        ids = tuple(item.value for item in items.elts)
        if isinstance(mapping.value.slice, ast.Name) and mapping.value.slice.id == generator.target.id:
            labels = ids
        else:
            labels = _formatted_values(mapping.value.slice, generator.target.id, ids)
            if labels is None:
                return False
    if len(ids) != len(set(ids)) or keys.keys() & set(ids):
        return False
    keys.update(zip(ids, labels, strict=True))
    return True
