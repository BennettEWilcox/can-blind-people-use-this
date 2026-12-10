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
