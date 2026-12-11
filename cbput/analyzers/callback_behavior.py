"""Investigate a bounded subset of Gradio callback behavior without executing it."""

import ast
from dataclasses import dataclass, replace

from cbput.analyzers.callback_effects import BodyEffect, trace_callback_body
from cbput.analyzers.context import ContextBindings, event_calls
from cbput.analyzers.modal_proxy import ProxyRelationship, click_forwarding, duplicate_element_id
from cbput.analyzers.remediation_context import ControlContext, collect_control_context


@dataclass(frozen=True)
class EventArgument:
    parameter: str
    expression: str
    line: int
    origin: str


@dataclass(frozen=True)
class StateChange:
    target: str
    target_line: int
    property: str
    value: str | bool | int | None
    line: int
    component: str = ""
    target_label: str = ""


@dataclass(frozen=True)
class SharedRegistration:
    line: int
    arguments: tuple[EventArgument, ...]
    differences: tuple[str, ...]


@dataclass(frozen=True)
class CallbackBehavior:
    event: str
    line: int
    definition_line: int | None = None
    arguments: tuple[EventArgument, ...] = ()
    shared: bool = False
    conditions: tuple[tuple[int, str, bool | None], ...] = ()
    changes: tuple[StateChange, ...] = ()
    uncertainties: tuple[str, ...] = ()
    body_effects: tuple[BodyEffect, ...] = ()
    body_uncertainties: tuple[str, ...] = ()
    shared_registrations: tuple[SharedRegistration, ...] = ()


@dataclass(frozen=True)
class ControlBehavior:
    context: ControlContext
    callbacks: tuple[CallbackBehavior, ...]
    proxy_indicators: tuple[str, ...]
    proxy_relationships: tuple[ProxyRelationship, ...] = ()


_UNKNOWN = object()
_COMPONENTS = frozenset({
    "Accordion", "Audio", "Button", "Checkbox", "Column", "Dropdown", "Group",
    "HTML", "Image", "JSON", "Number", "Radio", "Row", "Slider", "State", "Textbox",
})


def _argument(event, keywords, name, position):
    return keywords.get(name, event.args[position] if len(event.args) > position else None)


def _sequence(node):
    if node is None or isinstance(node, ast.Constant) and node.value is None:
        return ()
    return tuple(node.elts) if isinstance(node, (ast.Tuple, ast.List)) else (node,)


def _definition(event, keywords, bindings):
    callback = _argument(event, keywords, "fn", 0)
    return callback if isinstance(callback, ast.Lambda) else bindings.identity(callback)


def _literal(node):
    if isinstance(node, ast.Constant) and type(node.value) in (str, bool, int, type(None)):
        return node.value
    return _UNKNOWN


def _comparison(node, values):
    if not isinstance(node, ast.Compare) or len(node.ops) != 1:
        return None
    left = values.get(node.left.id, _UNKNOWN) if isinstance(node.left, ast.Name) else _literal(node.left)
    right = _literal(node.comparators[0])
    if left is _UNKNOWN or right is _UNKNOWN:
        return None
    op = node.ops[0]
    if isinstance(op, (ast.Is, ast.IsNot)) and right is None:
        return (left is None) == isinstance(op, ast.Is)
    if isinstance(op, (ast.Eq, ast.NotEq)):
        return (left == right) == isinstance(op, ast.Eq)
    return None


def _returns(statements, values, conditions, notes, depth=0):
    """Return candidate expressions and whether a path can fall through."""
    if depth == 32:
        notes.append("Callback branch nesting exceeded the analysis limit.")
        return [], True
    returns = []
    for statement in statements:
        if isinstance(statement, ast.Return):
            return returns + [(statement.lineno, statement.value)], False
        if isinstance(statement, ast.If):
            result = _comparison(statement.test, values)
            conditions.append((statement.lineno, ast.unparse(statement.test), result))
            if result is None:
                notes.append(f"Condition at line {statement.lineno} could not be resolved.")
            falls_through = False
            for outcome, branch in ((True, statement.body), (False, statement.orelse)):
                if result is None or result == outcome:
                    branch_returns, branch_falls_through = _returns(
                        branch, values, conditions, notes, depth + 1
                    )
                    returns.extend(branch_returns)
                    falls_through |= branch_falls_through
            if not falls_through:
                return returns, False
        elif not (isinstance(statement, ast.Pass) or
                  isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Constant)
                  and isinstance(statement.value.value, str)):
            notes.append(f"Unsupported callback statement at line {statement.lineno}.")
            return returns, True
    return returns, True


def _simple_annotation(node):
    if node is None or isinstance(node, ast.Constant) and node.value is None:
        return True
    if isinstance(node, ast.Name):
        return node.id in {"str", "bool", "int", "float", "list", "dict", "tuple"}
    return (isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr)
            and _simple_annotation(node.left) and _simple_annotation(node.right))


def _gradio_attribute(node, bindings):
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
        kind, origin, scope = bindings.index.binding(node.value.id, node.value)
        if (kind == "gradio_module" and isinstance(origin, ast.Import)
                and scope is bindings.index.root and origin in scope.node.body
                and (origin.lineno, origin.col_offset) < (node.lineno, node.col_offset)
                and not any(
                    isinstance(other, ast.Attribute) and isinstance(other.ctx, (ast.Store, ast.Del))
                    and isinstance(other.value, ast.Name) and other.value.id == node.value.id
                    for other in bindings.index.locations
                )
                and any(alias.name == "gradio" and (alias.asname or alias.name) == node.value.id
                        for alias in origin.names)):
            return node.attr
    return None


def _component(node, bindings):
    constructor = bindings.value(node)
    return (isinstance(constructor, ast.Call)
            and _gradio_attribute(constructor.func, bindings) in _COMPONENTS)


def _changes(line, expression, outputs, bindings, notes):
    result = _sequence(expression)
    if not outputs or len(result) != len(outputs):
        notes.append(f"Return at line {line} could not be mapped to its event outputs.")
        return ()
    changes = []
    for output, update in zip(outputs, result):
        target = bindings.identity(output)
        if not isinstance(target, ast.Name) or not _component(output, bindings):
            notes.append(f"Output binding at line {output.lineno} was not resolved to a supported component.")
            continue
        if not isinstance(update, ast.Call) or _gradio_attribute(update.func, bindings) not in {"update", "skip"}:
            notes.append(f"Return expression at line {line} has unsupported effects.")
            continue
        if update.args or None in {keyword.arg for keyword in update.keywords} or len({keyword.arg for keyword in update.keywords}) != len(update.keywords):
            notes.append(f"Expanded update arguments at line {line} are unresolved.")
            continue
        if update.func.attr == "skip" and update.keywords:
            notes.append(f"Skip expression at line {line} has unsupported arguments.")
            continue
        constructor = bindings.value(output)
        component = _gradio_attribute(constructor.func, bindings)
        labels = [keyword.value for keyword in constructor.keywords if keyword.arg == "label"]
        label = ""
        if len(labels) == 1 and all(keyword.arg is not None for keyword in constructor.keywords):
            literal = _literal(labels[0])
            if isinstance(literal, str):
                label = literal
        for keyword in update.keywords:
            value = _literal(keyword.value)
            if (keyword.arg == "visible" and type(value) is bool
                    or keyword.arg == "value" and value is not _UNKNOWN):
                changes.append(StateChange(target.id, target.lineno, keyword.arg, value, line, component, label))
            else:
                notes.append(f"Update property {keyword.arg} at line {line} is unresolved.")
    return tuple(changes)


def _investigate(event, keywords, definition, shared, bindings, prior_notes):
    notes = list(prior_notes)
    args = ()
    conditions = []
    changes = ()
    body_values = {}
    body_guards = ()
    if not isinstance(definition, (ast.FunctionDef, ast.Lambda)):
        notes.append("Callback body is unavailable for static investigation.")
    elif (notes or getattr(definition, "decorator_list", ())
          or definition.args.vararg or definition.args.kwarg or definition.args.kwonlyargs
          or any(isinstance(arg, ast.Starred) for arg in event.args)
          or any(keyword.arg is None for keyword in event.keywords)
          or len(event.args) > 3 or len(keywords) != len(event.keywords)
          or any(name in keywords for name in ("fn", "inputs", "outputs")[:len(event.args)])):
        notes.append("Callback signature or event binding could not be modeled safely.")
    else:
        inputs = _sequence(_argument(event, keywords, "inputs", 1))
        outputs = _sequence(_argument(event, keywords, "outputs", 2))
        parameters = definition.args.posonlyargs + definition.args.args
        first_default = len(parameters) - len(definition.args.defaults)
        values = {}
        arguments = []
        if (any(not isinstance(node, ast.Name) for node in inputs)
                or any(not _simple_annotation(parameter.annotation) for parameter in parameters)
                or not first_default <= len(inputs) <= len(parameters)):
            notes.append("Event inputs could not be mapped to callback parameters.")
        else:
            for index, parameter in enumerate(parameters):
                if index < len(inputs):
                    node = inputs[index]
                    origin = "event input"
                else:
                    node = definition.args.defaults[index - first_default]
                    origin = "default"
                    values[parameter.arg] = _literal(node)
                arguments.append(EventArgument(parameter.arg, ast.unparse(node), node.lineno, origin))
            args = tuple(arguments)
            verified_inputs = all(_component(node, bindings) for node in inputs)
            body_values = {name: value for name, value in values.items() if value is not _UNKNOWN}
            if not verified_inputs:
                body_guards = (f"Assuming positional event binding at line {event.lineno}.",)
                notes.append("One or more positional input bindings need independent verification.")
                returns, falls_through = [], False
            elif isinstance(definition, ast.Lambda):
                returns, falls_through = [(definition.lineno, definition.body)], False
            else:
                returns, falls_through = _returns(definition.body, values, conditions, notes)
            if falls_through:
                notes.append("A callback path has no modeled return.")
            paths = tuple(_changes(line, value, outputs, bindings, notes) for line, value in returns)
            if len(paths) > 1 and len({tuple((c.target, c.target_line, c.property, c.value) for c in path) for path in paths}) > 1:
                notes.append("Callback paths produce different modeled effects.")
            changes = tuple(change for path in paths for change in path)
    if isinstance(definition, ast.FunctionDef):
        observed = {(line, expression) for line, expression, _ in conditions}
        for node in ast.walk(definition):
            if isinstance(node, ast.If) and bindings.scope(node).node is definition:
                site = (node.lineno, ast.unparse(node.test))
                if site not in observed:
                    conditions.append((*site, None))
        conditions.sort(key=lambda item: item[:2])
    body_effects, body_notes = (), ()
    if isinstance(definition, (ast.FunctionDef, ast.Lambda)):
        body_effects, body_notes = trace_callback_body(definition, bindings, body_values, guards=body_guards)
    return CallbackBehavior(event.func.attr, event.lineno, getattr(definition, "lineno", None),
                            args, shared, tuple(conditions), changes, tuple(dict.fromkeys(notes)),
                            body_effects, body_notes)


def _registration_comparison(callback, other):
    current = {argument.parameter: (argument.origin, argument.expression) for argument in callback.arguments}
    peer = {argument.parameter: (argument.origin, argument.expression) for argument in other.arguments}
    differences = tuple(name for name in current if name in peer and current[name] != peer[name])
    return SharedRegistration(other.line, other.arguments, differences)


def _html_outputs(event, keywords, bindings):
    relationships = []
    for output in _sequence(_argument(event, keywords, "outputs", 2)):
        constructor = bindings.value(output)
        if not isinstance(constructor, ast.Call):
            continue
        func = constructor.func
        if _gradio_attribute(func, bindings) == "HTML":
            certainty = "source component binding"
        elif (isinstance(func, ast.Attribute) and func.attr == "HTML"
              and isinstance(func.value, ast.Name) and func.value.id in {"gr", "gradio"}
              and bindings.index.resolve(func.value.id, func.value) == "unbound"):
            certainty = "unresolved framework binding"
        else:
            continue
        relationships.append(ProxyRelationship(
            "HTML event output", output.lineno, ast.unparse(constructor),
            ast.unparse(output), certainty,
        ))
    return relationships


def investigate_control(tree, finding, imported_bindings=None):
    """Return source observations for one Gradio finding, if its context resolves."""
    context = collect_control_context(tree, finding, imported_bindings)
    if context is None:
        return None
    bindings = ContextBindings(tree, imported_bindings)
    events = [(event, keywords, _definition(event, keywords, bindings))
              for event, keywords in event_calls(tree)]
    control = next((target for target, node in bindings.values.items()
                    if isinstance(node, ast.Call)
                    and (node.lineno, node.col_offset + 1) == (finding.line, finding.column) and target.id == context.variable), None)
    indicators = []
    if context.visibility_expression == "False":
        indicators.append("The registered source control is explicitly hidden.")
    elif context.visibility_expression and context.visibility_expression != "True":
        indicators.append("The registered source control has unresolved visibility.")
    if context.naming_evidence:
        indicators.append("The finding contains separate accessible naming evidence.")
    parents = {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}
    callbacks = []
    relationships = list(click_forwarding(tree, bindings, context.element_id))
    if relationships:
        indicators.append("Source HTML can forward a click to this event control. Rendered identity is unresolved.")
        if len(relationships) > 1:
            indicators.append("Multiple source forwarding sites match this ID. Verify which sites coexist and activate it.")
        if duplicate_element_id(tree, context.element_id):
            indicators.append("Multiple source declarations use this element ID. The runtime target may be ambiguous.")
        indicators.extend(f"Line {link.line}: {link.markup_note}" for link in relationships if link.markup_note)
    for callback in context.callbacks:
        matches = [(event, keywords, definition) for event, keywords, definition in events
                   if control is not None and bindings.identity(event.func.value) is control
                   and (event.func.attr, event.lineno) == (callback.event, callback.line)]
        if len(matches) != 1:
            callbacks.append(CallbackBehavior(callback.event, callback.line,
                             uncertainties=("Event registration could not be uniquely resolved.",)))
            continue
        event, keywords, definition = matches[0]
        parent = parents.get(event)
        if ("js" in keywords or "cancels" in keywords
                or isinstance(parent, ast.Attribute) and parent.attr in {"then", "success", "failure"}):
            indicators.append(f"Event at line {event.lineno} has a JavaScript, cancellation, or event-chain link.")
        if "batch" in keywords and _literal(keywords["batch"]) is not False:
            indicators.append(f"Event at line {event.lineno} has batching that requires review.")
        peers = [(other_event, other_keywords) for other_event, other_keywords, other in events
                 if definition is not None and other is definition and other_event is not event]
        current = _investigate(event, keywords, definition, bool(peers), bindings, callback.uncertainties)
        comparisons = tuple(_registration_comparison(
            current, _investigate(other, other_keywords, definition, True, bindings, ())
        ) for other, other_keywords in peers)
        callbacks.append(replace(current, shared_registrations=comparisons))
        relationships.extend(_html_outputs(event, keywords, bindings))
    if any(link.kind == "HTML event output" for link in relationships):
        indicators.append("The event updates HTML. Verify the rendered control and activation path.")
    return ControlBehavior(context, tuple(callbacks), tuple(dict.fromkeys(indicators)),
                           tuple(dict.fromkeys(relationships)))
