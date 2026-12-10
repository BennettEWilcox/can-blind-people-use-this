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

        lookup_found = False
        assignment_found = False

        for node in walk(body):
            function, arguments = call_details(node)

            if (
                function == "document.getElementById"
                and len(arguments) == 1
                and arguments[0].type == "identifier"
                and text(arguments[0]) == element_id
            ):
                lookup_found = True

            if (
                function.endswith(".setAttribute")
                and len(arguments) == 2
                and arguments[0].type == "string"
                and text(arguments[0]) in {
                    "'aria-label'",
                    '"aria-label"',
                }
                and arguments[1].type == "identifier"
                and text(arguments[1]) == label
            ):
                assignment_found = True

        if lookup_found and assignment_found:
            return True

    return False
