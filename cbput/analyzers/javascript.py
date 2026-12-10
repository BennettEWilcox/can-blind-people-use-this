"""Syntax-aware JavaScript accessibility analysis."""

from tree_sitter import Language, Parser
import tree_sitter_javascript


LANGUAGE = Language(
    tree_sitter_javascript.language()
)


def walk(node):
    """Traverse syntax nodes without executing source."""
    stack = [node]

    while stack:
        current = stack.pop()
        yield current
        stack.extend(reversed(current.named_children))


def text(node):
    if node is None:
        return ""

    return node.text.decode("utf-8")


def call_details(node):
    if node.type != "call_expression":
        return "", []

    function = node.child_by_field_name("function")
    arguments = node.child_by_field_name("arguments")

    if function is None or arguments is None:
        return "", []

    return text(function), [
        item for item in arguments.named_children
        if item.type != "comment"
    ]



def member_call(node):
    """Return receiver, property and arguments."""
    if node is None or node.type != "call_expression":
        return "", "", []

    function = node.child_by_field_name("function")

    if function is None or function.type != "member_expression":
        return "", "", []

    receiver = function.child_by_field_name("object")
    property_node = function.child_by_field_name("property")

    if receiver is None or receiver.type != "identifier":
        return "", "", []

    _, arguments = call_details(node)

    return text(receiver), text(property_node), arguments


def is_button_selector(arguments):
    return (
        len(arguments) == 1
        and arguments[0].type == "string"
        and text(arguments[0]) in {
            "'button'", '"button"'
        }
    )


def element_origin(node, origins, element_id):
    """Recognize supported DOM element reference patterns."""
    if node is None:
        return False

    if node.type == "identifier":
        return text(node) in origins

    if node.type == "call_expression":
        receiver, method, arguments = member_call(node)

        if (
            receiver == "document"
            and method == "getElementById"
            and len(arguments) == 1
            and arguments[0].type == "identifier"
            and text(arguments[0]) == element_id
        ):
            return True

        if (
            receiver in origins
            and method == "querySelector"
            and is_button_selector(arguments)
        ):
            return True

    if node.type == "ternary_expression":
        condition = node.child_by_field_name("condition")
        consequence = node.child_by_field_name("consequence")
        alternative = node.child_by_field_name("alternative")

        receiver, method, arguments = member_call(condition)

        return (
            receiver in origins
            and method == "matches"
            and is_button_selector(arguments)
            and consequence is not None
            and consequence.type == "identifier"
            and text(consequence) == receiver
            and member_call(alternative)[0] == receiver
            and member_call(alternative)[1] == "querySelector"
            and is_button_selector(
                member_call(alternative)[2]
            )
        )

    return False


def loop_has_related_assignment(body, element_id, label):
    """Track a restricted set of immutable DOM references."""

    origins = set()
    declarations = {}
    unsafe = {element_id, label}

    nodes = list(walk(body))

    # Reject nested functions and loops in this limited analysis.
    unsupported = {
        "function_declaration",
        "function_expression",
        "arrow_function",
        "generator_function",
        "generator_function_declaration",
        "for_statement",
        "for_in_statement",
        "while_statement",
        "do_statement",
        "class_declaration",
        "class",
    }

    if any(node.type in unsupported for node in nodes):
        return False

    for node in nodes:
        if node.type == "variable_declarator":
            name = node.child_by_field_name("name")

            if name is None:
                continue

            if name.type != "identifier":
                return False

            key = text(name)
            declarations[key] = declarations.get(key, 0) + 1

        elif node.type in {
            "assignment_expression",
            "augmented_assignment_expression",
            "update_expression",
        }:
            target = node.child_by_field_name("left")

            if target is None:
                target = node.child_by_field_name("argument")

            if target is None:
                return False

            if target.type == "identifier":
                unsafe.add(text(target))
            elif target.type != "member_expression":
                return False

    if any(
        name in declarations
        for name in (element_id, label)
    ):
        return False

    for node in nodes:
        if node.type in {
            "assignment_expression",
            "augmented_assignment_expression",
            "update_expression",
        }:
            target = node.child_by_field_name("left")
            if target is None:
                target = node.child_by_field_name("argument")

            if (
                target is not None
                and target.type == "identifier"
                and text(target) in {element_id, label}
            ):
                return False

    # Only recognize direct loop-body const declarations.
    for statement in body.named_children:

        if statement.type == "lexical_declaration":
            if not any(
                child.type == "const"
                for child in statement.children
            ):
                continue

            for node in statement.named_children:
                if node.type != "variable_declarator":
                    continue

                name = node.child_by_field_name("name")
                value = node.child_by_field_name("value")

                if name is None or name.type != "identifier":
                    continue

                key = text(name)

                if (
                    key not in unsafe
                    and declarations.get(key) == 1
                    and element_origin(
                        value, origins, element_id
                    )
                ):
                    origins.add(key)

        for node in walk(statement):
            receiver, method, arguments = member_call(node)

            if (
                receiver in origins
                and method == "setAttribute"
                and len(arguments) == 2
                and arguments[0].type == "string"
                and text(arguments[0]) in {
                    "'aria-label'", '"aria-label"'
                }
                and arguments[1].type == "identifier"
                and text(arguments[1]) == label
            ):
                return True

    return False


def has_mapped_aria_assignment(script):
    """Detect mapped accessible naming syntax conservatively."""

    parser = Parser(LANGUAGE)
    tree = parser.parse(script.encode("utf-8"))

    if tree.root_node.has_error:
        return False

    for loop in walk(tree.root_node):

        if loop.type != "for_in_statement":
            continue

        left = loop.child_by_field_name("left")
        right = loop.child_by_field_name("right")
        body = loop.child_by_field_name("body")

        if left is None or right is None or body is None:
            continue

        patterns = [
            node for node in walk(left)
            if node.type == "array_pattern"
        ]

        if len(patterns) != 1:
            continue

        variables = patterns[0].named_children

        if len(variables) != 2:
            continue

        if any(
            node.type != "identifier"
            for node in variables
        ):
            continue

        element_id, label = map(text, variables)

        function, arguments = call_details(right)

        if function != "Object.entries":
            continue

        if len(arguments) != 1:
            continue

        if loop_has_related_assignment(
            body, element_id, label
        ):
            return True

    return False


def member_path(node):
    """Resolve supported identifier and property paths."""
    if node is None:
        return None

    if node.type == "identifier":
        return (text(node),)

    if node.type == "member_expression":
        base = member_path(
            node.child_by_field_name("object")
        )
        prop = node.child_by_field_name("property")

        if base and prop is not None:
            if prop.type == "property_identifier":
                return base + (text(prop),)

    return None


def parameter_origin(node, origins):
    """Trace supported expressions to event parameter positions."""
    if node is None:
        return None

    path = member_path(node)

    if path is not None:
        return origins.get(path)

    if node.type == "parenthesized_expression":
        children = [
            child for child in node.named_children
            if child.type != "comment"
        ]

        if len(children) == 1:
            return parameter_origin(children[0], origins)

    if node.type == "binary_expression":
        operator = node.child_by_field_name("operator")
        left = node.child_by_field_name("left")
        right = node.child_by_field_name("right")

        # An empty fallback cannot introduce unrelated labels.
        if (
            text(operator) in {"||", "??"}
            and right is not None
            and right.type == "object"
            and not right.named_children
        ):
            return parameter_origin(left, origins)

    return None


def invalidate_origin(origins, path):
    """Discard a changed path and its related properties."""
    for key in list(origins):
        if (
            key[:len(path)] == path
            or path[:len(key)] == key
        ):
            origins.pop(key, None)


def mapped_loop_origin(loop, origins):
    """Associate a recognized ARIA assignment with its input."""
    left = loop.child_by_field_name("left")
    right = loop.child_by_field_name("right")
    body = loop.child_by_field_name("body")

    if left is None or right is None or body is None:
        return None

    if not any(child.type == "of" for child in loop.children):
        return None

    if left.type != "array_pattern":
        return None

    variables = left.named_children

    if (
        len(variables) != 2
        or any(node.type != "identifier" for node in variables)
    ):
        return None

    element_id, label = map(text, variables)

    function, arguments = call_details(right)

    if function != "Object.entries" or len(arguments) != 1:
        return None

    origin = parameter_origin(arguments[0], origins)

    if origin is None:
        return None

    if loop_has_related_assignment(body, element_id, label):
        return origin

    return None


def plain_parameters(function):
    """Resolve simple positional parameters only."""
    parameters = function.child_by_field_name("parameters")

    if parameters is None:
        parameter = function.child_by_field_name("parameter")

        if parameter is not None and parameter.type == "identifier":
            return [text(parameter)]

        return None

    children = [
        child for child in parameters.named_children
        if child.type != "comment"
    ]

    if any(child.type != "identifier" for child in children):
        return None

    names = [text(child) for child in children]

    if len(names) != len(set(names)):
        return None

    return names


def inspect_provenance_block(body, origins, depth=0):
    """Track a restricted, ordered sequence of data-flow operations."""
    if body is None or body.type != "statement_block":
        return set()

    if depth > 8:
        return set()

    origins = dict(origins)
    functions = {}
    detected = set()

    # Reject ambiguous declarations and unsupported shadowing.
    declarations = set()

    for statement in body.named_children:
        if statement.type in {
            "lexical_declaration", "variable_declaration"
        }:
            for node in statement.named_children:
                if node.type != "variable_declarator":
                    continue

                name = node.child_by_field_name("name")

                if name is None or name.type != "identifier":
                    return set()

                key = text(name)

                if key in declarations:
                    return set()

                declarations.add(key)

    if declarations.intersection(
        {"window", "document", "Object"}
    ):
        return set()

    if declarations.intersection(
        key[0] for key in origins if len(key) == 1
    ):
        return set()

    for statement in body.named_children:
        if statement.type == "comment":
            continue

        if statement.type in {
            "lexical_declaration", "variable_declaration"
        }:
            immutable = any(
                child.type == "const"
                for child in statement.children
            )

            for node in statement.named_children:
                if node.type != "variable_declarator":
                    continue

                name = text(node.child_by_field_name("name"))
                value = node.child_by_field_name("value")

                invalidate_origin(origins, (name,))
                functions.pop(name, None)

                if not immutable or value is None:
                    continue

                if value.type in {
                    "arrow_function", "function_expression"
                }:
                    if plain_parameters(value) == []:
                        functions[name] = value

                    continue

                origin = parameter_origin(value, origins)

                if origin is not None:
                    origins[(name,)] = origin

            continue

        if statement.type == "for_in_statement":
            origin = mapped_loop_origin(statement, origins)

            if origin is not None:
                detected.add(origin)

            # Do not propagate state through arbitrary loop effects.
            origins.clear()
            functions.clear()
            continue

        if statement.type == "expression_statement":
            children = [
                node for node in statement.named_children
                if node.type != "comment"
            ]

            if len(children) != 1:
                break

            expression = children[0]

            if expression.type == "assignment_expression":
                left = expression.child_by_field_name("left")
                right = expression.child_by_field_name("right")
                path = member_path(left)

                if path is None:
                    break

                # Capture origins before replacing the state object.
                properties = {}

                if (
                    len(path) == 2
                    and path[0] == "window"
                    and right is not None
                    and right.type == "object"
                ):
                    seen = set()
                    valid = True

                    for pair in right.named_children:
                        if pair.type == "comment":
                            continue

                        if pair.type != "pair":
                            valid = False
                            break

                        key = pair.child_by_field_name("key")
                        value = pair.child_by_field_name("value")

                        if (
                            key is None
                            or key.type != "property_identifier"
                            or text(key) in seen
                        ):
                            valid = False
                            break

                        seen.add(text(key))
                        origin = parameter_origin(value, origins)

                        if origin is not None:
                            properties[path + (text(key),)] = origin

                    if not valid:
                        properties.clear()

                invalidate_origin(origins, path)

                if len(path) == 1:
                    functions.pop(path[0], None)

                origins.update(properties)

                # Allow exporting a known function reference.
                if (
                    len(path) == 2
                    and path[0] == "window"
                    and right is not None
                    and right.type == "identifier"
                    and text(right) in functions
                ):
                    continue

                if properties or len(path) == 1:
                    continue

                # Unknown property writes may affect tracked state.
                origins.clear()
                functions.clear()
                continue

            if expression.type == "call_expression":
                name, arguments = call_details(expression)

                if name in functions and not arguments:
                    function = functions[name]

                    detected.update(
                        inspect_provenance_block(
                            function.child_by_field_name("body"),
                            origins,
                            depth + 1,
                        )
                    )

                # Unknown calls or function side effects are barriers.
                origins.clear()
                functions.clear()
                continue

        # Unsupported control flow is a conservative barrier.
        break

    return detected


def mapped_aria_input_indices(script):
    """Return event parameter positions linked to ARIA assignments."""
    parser = Parser(LANGUAGE)
    root = parser.parse(script.encode("utf-8")).root_node

    if root.has_error:
        return set()

    nodes = [
        node for node in root.named_children
        if node.type != "comment"
    ]

    if len(nodes) != 1:
        return set()

    function = nodes[0]

    while function.type in {
        "expression_statement", "parenthesized_expression"
    }:
        children = [
            node for node in function.named_children
            if node.type != "comment"
        ]

        if len(children) != 1:
            return set()

        function = children[0]

    if function.type not in {
        "arrow_function", "function_expression"
    }:
        return set()

    parameters = plain_parameters(function)

    if parameters is None:
        return set()

    if set(parameters).intersection(
        {"window", "document", "Object"}
    ):
        return set()

    origins = {
        (name,): index
        for index, name in enumerate(parameters)
    }

    return inspect_provenance_block(
        function.child_by_field_name("body"),
        origins,
    )
