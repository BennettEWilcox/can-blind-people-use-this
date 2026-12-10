"""Extract preliminary functional evidence from control context."""

import ast

from cbput.analyzers.intent_identifiers import interpret_identifier
from cbput.functional_intent import IntentEvidence, aggregate_intent


def identifier_evidence(origin, identifier, line, *, expression=None):
    actions, targets = interpret_identifier(identifier)
    target = " ".join(targets)
    return tuple(
        IntentEvidence(origin, expression or identifier, line, "suggestive", action, target)
        for action in actions
    )


def callback_identifiers(expression):
    """Recognize names, attribute chains, and simple lambda call targets."""
    try:
        node = ast.parse(expression, mode="eval").body
    except (SyntaxError, ValueError):
        return ()
    if isinstance(node, ast.Lambda) and isinstance(node.body, ast.Call):
        call = node.body
        if any(not isinstance(arg, (ast.Name, ast.Constant)) for arg in call.args):
            return ()
        if any(
            keyword.arg is None or not isinstance(keyword.value, (ast.Name, ast.Constant))
            for keyword in call.keywords
        ):
            return ()
        node = call.func
    if isinstance(node, ast.Name):
        return (node.id,)
    if isinstance(node, ast.Attribute):
        attribute = node.attr
        while isinstance(node, ast.Attribute):
            node = node.value
        if isinstance(node, ast.Name):
            return (attribute,)
    return ()


def collect_identifier_evidence(context):
    evidence = list(identifier_evidence("control_variable", context.variable, context.finding.line))
    evidence.extend(identifier_evidence("element_id", context.element_id, context.finding.line))
    for callback in context.callbacks:
        for identifier in callback_identifiers(callback.expression):
            evidence.extend(identifier_evidence(
                "callback_identifier", identifier, callback.line, expression=callback.expression
            ))
    return tuple(evidence)


def associated_identifiers(expression):
    """Extract direct names, including those in literal lists and tuples."""
    if not expression:
        return ()
    try:
        node = ast.parse(expression, mode="eval").body
    except (SyntaxError, ValueError):
        return ()
    nodes = node.elts if isinstance(node, (ast.List, ast.Tuple)) else [node]
    return tuple(item.id for item in nodes if isinstance(item, ast.Name))


def collect_associated_evidence(context):
    """Record associated objects without making behavioral assertions."""
    evidence = []
    for callback in context.callbacks:
        groups = (
            ("callback_input", associated_identifiers(callback.inputs_expression), callback.line),
            ("callback_output", associated_identifiers(callback.outputs_expression), callback.line),
            ("callback_parameter", callback.parameters, callback.definition_line or callback.line),
        )
        for origin, identifiers, line in groups:
            for identifier in identifiers:
                _, targets = interpret_identifier(identifier)
                if targets:
                    evidence.append(IntentEvidence(
                        origin, identifier, line, "suggestive", target=" ".join(targets)
                    ))
    return tuple(evidence)


def collect_functional_intent(context):
    """Aggregate source hints while keeping control and callback uncertainties."""
    uncertainties = list(context.uncertainties)
    for callback in context.callbacks:
        uncertainties.extend(f"Callback at line {callback.line}: {note}" for note in callback.uncertainties)
        if callback.expression != "None" and not callback_identifiers(callback.expression):
            uncertainties.append(f"Callback expression at line {callback.line} is unsupported.")
    evidence = collect_identifier_evidence(context) + collect_associated_evidence(context)
    return aggregate_intent(context.finding, evidence, uncertainties=uncertainties)
