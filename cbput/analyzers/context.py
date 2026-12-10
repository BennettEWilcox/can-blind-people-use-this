"""Conservative cross-language remediation evidence."""

import ast
from dataclasses import replace

from cbput.models import Finding
from cbput.analyzers.javascript import mapped_aria_input_indices


def named_assignments(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    yield target.id, node.value


def literal_id_collections(tree):
    collections = {}

    for name, value in named_assignments(tree):
        if not isinstance(value, (ast.List, ast.Tuple)):
            continue

        if value.elts and all(
            isinstance(item, ast.Constant)
            and isinstance(item.value, str)
            for item in value.elts
        ):
            collections[name] = {
                item.value for item in value.elts
            }

    return collections


def generated_label_collections(tree, collections):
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

        if generator.iter.id in collections:
            candidates.add(generator.iter.id)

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


def unique_assignments(tree):
    """Exclude names with multiple explicit assignments."""
    values = {}
    duplicates = set()

    for name, value in named_assignments(tree):
        if name in values:
            duplicates.add(name)
        values[name] = value

    return {
        name: value
        for name, value in values.items()
        if name not in duplicates
    }


def component_sequence(node, assignments):
    """Resolve literal component lists or named sequences."""
    if isinstance(node, ast.Name):
        node = assignments.get(node.id)

    if not isinstance(node, (ast.List, ast.Tuple)):
        return None

    if any(
        not isinstance(item, ast.Name)
        for item in node.elts
    ):
        return None

    return [item.id for item in node.elts]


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


def returned_mapping(node, collections):
    """Recognize a mapping returned directly or via gr.update."""
    if isinstance(node, ast.Call):
        if not (
            isinstance(node.func, ast.Attribute)
            and node.func.attr == "update"
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id in {"gr", "gradio"}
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
        node, collections
    )

    if len(candidates) == 1:
        return next(iter(candidates))

    return None


def is_no_update(node):
    """Recognize explicit Gradio no-update operations."""
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id in {"gr", "gradio"}
        and node.func.attr in {"update", "skip"}
        and not node.args
        and not node.keywords
    )


def simple_call(node, name):
    """Recognize a single-argument named call."""
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == name
        and len(node.args) == 1
        and not node.keywords
    )


def is_no_update_return(value, outputs, assignments):
    """Recognize no-update returns matching output arity."""
    if isinstance(value, (ast.Tuple, ast.List)):
        return (
            len(value.elts) == len(outputs)
            and all(is_no_update(item) for item in value.elts)
        )

    if is_no_update(value):
        return len(outputs) == 1

    # Support tuple/list construction from a comprehension.
    if simple_call(value, "tuple") or simple_call(value, "list"):
        value = value.args[0]

    if not isinstance(value, ast.ListComp):
        return False

    if not is_no_update(value.elt):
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

    if not simple_call(generator.iter, "range"):
        return False

    length = generator.iter.args[0]

    if not simple_call(length, "len"):
        return False

    sequence = component_sequence(
        length.args[0], assignments
    )

    return sequence == outputs


def callback_mapping_outputs(tree, collections):
    """Associate returned label mappings with output components."""
    assignments = unique_assignments(tree)
    functions = {}
    duplicates = set()

    for node in ast.walk(tree):
        if isinstance(node, (
            ast.FunctionDef, ast.AsyncFunctionDef
        )):
            if node.name in functions:
                duplicates.add(node.name)
            functions[node.name] = node

    for node, keywords in event_calls(tree):
        callback = keywords.get("fn")

        if not isinstance(callback, ast.Name):
            continue

        if callback.id in duplicates:
            continue

        function = functions.get(callback.id)

        if function is None:
            continue

        outputs = component_sequence(
            keywords.get("outputs"), assignments
        )

        if not outputs:
            continue

        returns = list(callback_returns(function))

        # Explicit no-update paths do not replace label data.
        substantive_returns = [
            value for value in returns
            if not is_no_update_return(
                value, outputs, assignments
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
                item, collections
            )

            if collection:
                yield (
                    collection,
                    outputs[index],
                    node.lineno,
                    index,
                )


def bound_javascript(tree):
    """Identify scripts and their ordered event input components."""
    assignments = unique_assignments(tree)

    for node, keywords in event_calls(tree):
        inputs = component_sequence(
            keywords.get("inputs"), assignments
        )

        if not inputs:
            continue

        js = keywords.get("js")

        if isinstance(js, ast.Name):
            js = assignments.get(js.id)

        if (
            isinstance(js, ast.Constant)
            and isinstance(js.value, str)
        ):
            yield node.lineno, js.value, inputs


def apply_context(tree, findings):
    collections = literal_id_collections(tree)
    assignments = unique_assignments(tree)

    collections = {
        name: ids
        for name, ids in collections.items()
        if name in assignments
    }

    mappings = list(
        callback_mapping_outputs(tree, collections)
    )

    scripts = [
        (line, inputs, mapped_aria_input_indices(script))
        for line, script, inputs in bound_javascript(tree)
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
    connections = sorted(evidence[collection])

    details = "; ".join(
        f"callback line {callback_line}, "
        f"output index {output_index}, "
        f"component {component}, "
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
        ):
            finding = replace(
                finding,
                remediation_status="evidence_detected",
                evidence=(
                    f"Element ID occurs in {collection}; "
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
