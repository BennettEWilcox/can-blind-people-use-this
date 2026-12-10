"""Conservative cross-language remediation evidence."""

import ast
from dataclasses import replace

from cbput.models import Finding
from cbput.analyzers.scope import ScopeIndex
from cbput.analyzers.javascript import mapped_aria_input_indices


class ContextBindings:
    """Resolve source references using lexical binding identity."""

    def __init__(self, tree, imported_bindings=None):
        self.index = ScopeIndex(tree, imported_bindings)
        self.values = {}

        for node in ast.walk(tree):
            if not isinstance(node, ast.Assign):
                continue

            for target in node.targets:
                if not isinstance(target, ast.Name):
                    continue

                kind, definition, scope = self.index.binding(
                    target.id, target
                )

                if definition is target:
                    self.values[target] = node.value

    def identity(self, node):
        if not isinstance(node, ast.Name):
            return None

        kind, definition, scope = self.index.binding(
            node.id, node
        )

        if definition is None:
            return None

        # Reject references preceding a local definition.
        if (
            scope is self.index.locations.get(node)
            and getattr(definition, "lineno", 0)
            > getattr(node, "lineno", 0)
        ):
            return None

        return definition

    def value(self, node):
        return self.values.get(self.identity(node))

    def scope(self, node):
        return self.index.locations.get(node)


def literal_id_collections(bindings):
    collections = {}

    for definition, value in bindings.values.items():
        if not isinstance(value, (ast.List, ast.Tuple)):
            continue

        if value.elts and all(
            isinstance(item, ast.Constant)
            and isinstance(item.value, str)
            for item in value.elts
        ):
            collections[definition] = {
                item.value for item in value.elts
            }

    return collections


def generated_label_collections(tree, collections, bindings):
    """Find dictionaries mapping element IDs to label data."""
    candidates = set()

    for node in ast.walk(tree):
        if not isinstance(node, ast.DictComp):
            continue

        if len(node.generators) != 1:
            continue

        generator = node.generators[0]

        if not isinstance(generator.target, ast.Name):
            continue

        if not isinstance(generator.iter, ast.Name):
            continue

        if not isinstance(node.key, ast.Name):
            continue

        if node.key.id != generator.target.id:
            continue

        if generator.ifs:
            continue

        if not isinstance(node.value, ast.Subscript):
            continue

        references = {
            item.id for item in ast.walk(node.value)
            if isinstance(item, ast.Name)
        }

        if generator.target.id not in references:
            continue

        definition = bindings.identity(generator.iter)

        if definition in collections:
            candidates.add(definition)

    return candidates


def event_calls(tree):
    """Recognize supported event registration calls."""
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr in {
                "change", "input", "load", "click", "then"
            }
        ):
            keywords = {
                item.arg: item.value
                for item in node.keywords
                if item.arg is not None
            }
            yield node, keywords


def component_sequence(node, bindings):
    """Resolve component sequences to defining syntax nodes."""
    if isinstance(node, ast.Name):
        node = bindings.value(node)

    if not isinstance(node, (ast.List, ast.Tuple)):
        return None

    identities = [
        bindings.identity(item)
        for item in node.elts
    ]

    # Preserve unknown positions for unrelated components.
    return identities


def callback_returns(function):
    """Collect returns without descending into nested functions."""
    pending = list(function.body)

    while pending:
        node = pending.pop()

        if isinstance(node, ast.Return):
            yield node.value
            continue

        if isinstance(node, (
            ast.FunctionDef,
            ast.AsyncFunctionDef,
            ast.ClassDef,
            ast.Lambda,
        )):
            continue

        pending.extend(ast.iter_child_nodes(node))


def returned_mapping(node, collections, bindings):
    """Recognize a mapping returned directly or via gr.update."""
    if isinstance(node, ast.Call):
        if not (
            isinstance(node.func, ast.Attribute)
            and node.func.attr == "update"
            and isinstance(node.func.value, ast.Name)
            and (
            bindings.index.resolve(
                node.func.value.id, node.func.value
            ) == "gradio_module"
            or (
                node.func.value.id in {"gr", "gradio"}
                and bindings.index.resolve(
                    node.func.value.id, node.func.value
                ) == "unbound"
            )
        )
        ):
            return None

        values = [
            item.value
            for item in node.keywords
            if item.arg == "value"
        ]

        if len(values) != 1:
            return None

        node = values[0]

    if not isinstance(node, ast.DictComp):
        return None

    candidates = generated_label_collections(
        node, collections, bindings
    )

    if len(candidates) == 1:
        return next(iter(candidates))

    return None


def is_no_update(node, bindings):
    """Recognize explicit Gradio no-update operations."""
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and (
            bindings.index.resolve(
                node.func.value.id, node.func.value
            ) == "gradio_module"
            or (
                node.func.value.id in {"gr", "gradio"}
                and bindings.index.resolve(
                    node.func.value.id, node.func.value
                ) == "unbound"
            )
        )
        and node.func.attr in {"update", "skip"}
        and not node.args
        and not node.keywords
    )


def simple_call(node, name, bindings):
    """Recognize a single-argument named call."""
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == name
        and bindings.index.resolve(name, node.func) == "unbound"
        and len(node.args) == 1
        and not node.keywords
    )


def is_no_update_return(value, outputs, bindings):
    """Recognize no-update returns matching output arity."""
    if isinstance(value, (ast.Tuple, ast.List)):
        return (
            len(value.elts) == len(outputs)
            and all(is_no_update(item, bindings) for item in value.elts)
        )

    if is_no_update(value, bindings):
        return len(outputs) == 1

    # Support tuple/list construction from a comprehension.
    if simple_call(value, "tuple", bindings) or simple_call(value, "list", bindings):
        value = value.args[0]

    if not isinstance(value, ast.ListComp):
        return False

    if not is_no_update(value.elt, bindings):
        return False

    if len(value.generators) != 1:
        return False

    generator = value.generators[0]

    if (
        generator.ifs
        or generator.is_async
        or not isinstance(generator.target, ast.Name)
    ):
        return False

    if not simple_call(generator.iter, "range", bindings):
        return False

    length = generator.iter.args[0]

    if not simple_call(length, "len", bindings):
        return False

    sequence = component_sequence(
        length.args[0], bindings
    )

    return sequence == outputs


def callback_mapping_outputs(tree, collections, bindings):
    """Associate callback mappings with scoped output identities."""
    for node, keywords in event_calls(tree):
        callback = keywords.get("fn")
        function = bindings.identity(callback)

        if not isinstance(function, (
            ast.FunctionDef, ast.AsyncFunctionDef
        )):
            continue

        if function.decorator_list:
            continue

        outputs = component_sequence(
            keywords.get("outputs"), bindings
        )

        if not outputs:
            continue

        returns = list(callback_returns(function))

        # Explicit no-update paths do not replace label data.
        substantive_returns = [
            value for value in returns
            if not is_no_update_return(
                value, outputs, bindings
            )
        ]

        # Conflicting or unsupported substantive paths
        # remain unresolved.
        if len(substantive_returns) != 1:
            continue

        value = substantive_returns[0]

        if isinstance(value, (ast.Tuple, ast.List)):
            items = value.elts
        else:
            items = [value]

        if len(items) != len(outputs):
            continue

        for index, item in enumerate(items):
            collection = returned_mapping(
                item, collections, bindings
            )

            if collection and outputs[index] is not None:
                yield (
                    collection,
                    outputs[index],
                    node.lineno,
                    index,
                )


def bound_javascript(tree, bindings):
    """Identify scripts and their ordered event input components."""

    for node, keywords in event_calls(tree):
        inputs = component_sequence(
            keywords.get("inputs"), bindings
        )

        if not inputs:
            continue

        js = keywords.get("js")

        if isinstance(js, ast.Name):
            js = bindings.value(js)

        if (
            isinstance(js, ast.Constant)
            and isinstance(js.value, str)
        ):
            yield node.lineno, js.value, inputs


def apply_context(tree, findings, imported_bindings=None):
    bindings = ContextBindings(tree, imported_bindings)
    collections = literal_id_collections(bindings)

    mappings = list(
        callback_mapping_outputs(tree, collections, bindings)
    )

    scripts = [
        (line, inputs, mapped_aria_input_indices(script))
        for line, script, inputs in bound_javascript(tree, bindings)
    ]

    evidence = {}

    for collection, component, callback_line, index in mappings:
        for script_line, inputs, origins in scripts:
            if inputs.count(component) != 1:
                continue

            input_index = inputs.index(component)

            if input_index not in origins:
                continue

            evidence.setdefault(collection, set()).add(
                (
                    component,
                    callback_line,
                    index,
                    script_line,
                    input_index,
                )
            )

    # Multiple connected collections remain ambiguous.
    if len(evidence) != 1:
        return findings

    collection = next(iter(evidence))
    element_ids = collections[collection]
    collection_scope = bindings.scope(collection)
    connections = sorted(
        evidence[collection],
        key=lambda item: (
            item[0].id,
            item[0].lineno,
            *item[1:],
        ),
    )

    button_scopes = {}

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue

        if (
            isinstance(node.func, ast.Attribute)
            and node.func.attr == "Button"
        ) or (
            isinstance(node.func, ast.Name)
            and bindings.index.resolve(
                node.func.id, node.func
            ) == "gradio_button"
        ):
            button_scopes[
                (node.lineno, node.col_offset + 1)
            ] = bindings.scope(node)


    details = "; ".join(
        f"callback line {callback_line}, "
        f"output index {output_index}, "
        f"component {component.id}, "
        f"JavaScript event line {script_line}, "
        f"input index {input_index}"
        for (
            component,
            callback_line,
            output_index,
            script_line,
            input_index,
        ) in connections
    )

    updated = []

    for finding in findings:
        if (
            finding.rule_id == "CBPUT-GR001"
            and finding.element_id
            and finding.element_id in element_ids
            and button_scopes.get(
                (finding.line, finding.column)
            ) is collection_scope
        ):
            finding = replace(
                finding,
                remediation_status="evidence_detected",
                evidence=(
                    f"Element ID occurs in {collection.id}; "
                    "a callback return mapping was associated "
                    "with a Gradio output component also "
                    "present among JavaScript event inputs. "
                    f"Connections: {details}. "
                    "Supported JavaScript parameter-to-ARIA "
                    "data-flow pattern detected. "
                    "Complete scope resolution, control flow "
                    "and runtime behavior remain unverified."
                ),
            )

        updated.append(finding)

    return updated
