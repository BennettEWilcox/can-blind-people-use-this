"""Collect factual source context for accessibility remediation."""

import ast
from dataclasses import dataclass

from cbput.analyzers.context import ContextBindings, event_calls
from pathlib import Path
from cbput.models import Finding
from cbput.rules.gradio import analyze_gradio
from cbput.analyzers.components import literal_assignments, literal_label


@dataclass(frozen=True)
class CallbackContext:
    event: str
    expression: str
    line: int
    inputs_expression: str = ""
    outputs_expression: str = ""
    definition_line: int | None = None
    parameters: tuple[str, ...] = ()
    defaults: tuple[tuple[str, str], ...] = ()
    uncertainties: tuple[str, ...] = ()


@dataclass(frozen=True)
class RegistryEventHint:
    event: str
    line: int
    callback: str


@dataclass(frozen=True)
class ControlContext:
    finding: Finding
    constructor: str
    variable: str = ""
    label: str | None = None
    element_id: str = ""
    element_id_expression: str = ""
    css_classes: tuple[str, ...] = ()
    visibility_expression: str = ""
    callbacks: tuple[CallbackContext, ...] = ()
    naming_evidence: str = ""
    uncertainties: tuple[str, ...] = ()
    registry_target: str = ""
    registry_event_hints: tuple[RegistryEventHint, ...] = ()


def expression(node):
    return ast.unparse(node) if node is not None else ""


def literal_string(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def callback_signature(callback, bindings):
    if isinstance(callback, ast.Constant) and callback.value is None:
        return {"uncertainties": ("No Python callback specified.",)}
    definition = callback if isinstance(callback, ast.Lambda) else bindings.identity(callback)
    if not isinstance(definition, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
        return {"uncertainties": ("Callback definition not resolved.",)}
    args = definition.args
    positional = args.posonlyargs + args.args
    parameters = positional + ([args.vararg] if args.vararg else []) + args.kwonlyargs + ([args.kwarg] if args.kwarg else [])
    defaults = [(arg.arg, expression(value)) for arg, value in zip(positional[len(positional)-len(args.defaults):], args.defaults)]
    defaults.extend((arg.arg, expression(value)) for arg, value in zip(args.kwonlyargs, args.kw_defaults) if value is not None)
    result = {"definition_line": definition.lineno, "parameters": tuple(arg.arg for arg in parameters), "defaults": tuple(defaults)}
    if getattr(definition, "decorator_list", ()):
        result["uncertainties"] = ("Decorated callback runtime signature may differ.",)
    return result


def _registry_key(node, bindings):
    """Match a literal registry slot under a shared lexical root."""
    if not isinstance(node, ast.Subscript) or not isinstance(node.slice, ast.Constant):
        return None
    if not isinstance(node.slice.value, str):
        return None
    root = node.value
    attributes = []
    while isinstance(root, ast.Attribute):
        attributes.append(root.attr)
        root = root.value
    identity = bindings.identity(root)
    if identity is None:
        return None
    return identity, tuple(reversed(attributes)), node.slice.value


def _registry_hints(tree, target, bindings):
    key = _registry_key(target, bindings)
    if key is None:
        return ()
    if any(
        isinstance(node, ast.Subscript) and node is not target
        and isinstance(node.ctx, (ast.Store, ast.Del)) and _registry_key(node, bindings) == key
        for node in ast.walk(tree)
    ):
        return ()
    hints = []
    for event, arguments in event_calls(tree):
        if _registry_key(event.func.value, bindings) != key:
            continue
        callback = arguments.get("fn", event.args[0] if event.args else None)
        hints.append(RegistryEventHint(event.func.attr, event.lineno, expression(callback)))
    return tuple(sorted(hints, key=lambda hint: (hint.line, hint.event, hint.callback)))


def collect_control_context(tree, finding, imported_bindings=None):
    """Collect evidence without inferring control intent."""
    if finding.rule_id != "CBPUT-GR001":
        return None
    matches = [node for node in ast.walk(tree) if isinstance(node, ast.Call) and (node.lineno, node.col_offset + 1) == (finding.line, finding.column)]
    if len(matches) != 1:
        return None
    current = analyze_gradio(tree, Path(finding.file), imported_bindings)
    if not any((item.rule_id, item.line, item.column, item.confidence, item.element_id) == (finding.rule_id, finding.line, finding.column, finding.confidence, finding.element_id) for item in current):
        return None
    call = matches[0]
    bindings = ContextBindings(tree, imported_bindings)
    keywords = {item.arg: item.value for item in call.keywords if item.arg is not None}
    uncertainties = []
    if any(item.arg is None for item in call.keywords) or any(isinstance(item, ast.Starred) for item in call.args):
        uncertainties.append("Expanded constructor arguments are unresolved.")
    targets = [node.targets[0] for node in ast.walk(tree)
               if isinstance(node, ast.Assign) and node.value is call and len(node.targets) == 1]
    target = targets[0] if len(targets) == 1 else None
    variable = target.id if isinstance(target, ast.Name) else ""
    identity = bindings.identity(target)
    if identity is not None and identity is not target:
        identity = None
    registry_target = expression(target) if _registry_key(target, bindings) is not None else ""
    registry_event_hints = _registry_hints(tree, target, bindings) if registry_target else ()
    if identity is None:
        uncertainties.append("Unique control binding not established.")
    label_node = keywords.get("value", call.args[0] if call.args else None)
    label = literal_string(literal_label(label_node, bindings.index, literal_assignments(tree)))
    id_node = keywords.get("elem_id")
    element_id = literal_string(id_node) or ""
    if id_node is not None and literal_string(id_node) is None:
        uncertainties.append("Element ID is not a direct string literal.")
    class_node = keywords.get("elem_classes")
    css_classes = ()
    if literal_string(class_node) is not None:
        css_classes = (class_node.value,)
    elif isinstance(class_node, (ast.List, ast.Tuple)) and all(literal_string(item) is not None for item in class_node.elts):
        css_classes = tuple(item.value for item in class_node.elts)
    elif class_node is not None:
        uncertainties.append("CSS classes are not fully resolved.")
    callbacks = []
    if identity is not None:
        for event, arguments in event_calls(tree):
            if bindings.identity(event.func.value) is not identity:
                continue
            callback = arguments.get("fn", event.args[0] if event.args else None)
            if callback is not None:
                signature = callback_signature(callback, bindings)
                if any(isinstance(arg, ast.Starred) for arg in event.args) or any(kw.arg is None for kw in event.keywords):
                    signature["uncertainties"] = signature.get("uncertainties", ()) + ("Expanded event arguments are unresolved.",)
                callbacks.append(CallbackContext(
                    event.func.attr, expression(callback), event.lineno,
                    inputs_expression=expression(arguments.get("inputs", event.args[1] if len(event.args)>1 else None)),
                    outputs_expression=expression(arguments.get("outputs", event.args[2] if len(event.args)>2 else None)),
                    **signature,
                ))
    callbacks.sort(key=lambda item: (item.line, item.event, item.expression))
    return ControlContext(finding=finding, constructor=expression(call.func), variable=variable, label=label, element_id=element_id, element_id_expression=expression(id_node), css_classes=css_classes, visibility_expression=expression(keywords.get("visible")), callbacks=tuple(callbacks), naming_evidence=finding.evidence, uncertainties=tuple(uncertainties), registry_target=registry_target, registry_event_hints=registry_event_hints)
