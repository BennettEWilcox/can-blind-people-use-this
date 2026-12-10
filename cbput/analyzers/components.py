"""Conservative recognition of inherited button constructors."""

import ast


def forwards_constructor(node):
    if node.decorator_list or node.keywords:
        return False

    if any(
        isinstance(child, ast.Name)
        and child.id in {"__init__", "__new__"}
        and isinstance(child.ctx, (ast.Store, ast.Del))
        for statement in node.body
        for child in ast.walk(statement)
    ):
        return False

    if any(
        isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
        and item.name in {"__new__", "__getattribute__"}
        for item in node.body
    ):
        return False

    constructors = [
        item for item in node.body
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
        and item.name == "__init__"
    ]

    if not constructors:
        return not any(
            isinstance(item, (ast.Assign, ast.AnnAssign))
            and any(
                isinstance(child, ast.Name)
                and child.id in {"__init__", "__new__"}
                and isinstance(child.ctx, ast.Store)
                for child in ast.walk(item)
            )
            for item in node.body
        )

    if len(constructors) != 1:
        return False

    method = constructors[0]
    args = method.args

    if (
        isinstance(method, ast.AsyncFunctionDef)
        or method.decorator_list
        or not args.vararg
        or not args.kwarg
        or len(args.args) != 1
        or args.posonlyargs
        or args.kwonlyargs
        or args.defaults
    ):
        return False

    statements = list(method.body)

    if (
        statements
        and isinstance(statements[0], ast.Expr)
        and isinstance(statements[0].value, ast.Constant)
        and isinstance(statements[0].value.value, str)
    ):
        statements.pop(0)

    if not statements:
        return False

    final = statements[-1]

    if not isinstance(final, ast.Expr):
        return False

    call = final.value

    if not isinstance(call, ast.Call):
        return False

    func = call.func

    if (
        not isinstance(func, ast.Attribute)
        or func.attr != "__init__"
        or not isinstance(func.value, ast.Call)
        or not isinstance(func.value.func, ast.Name)
        or func.value.func.id != "super"
        or func.value.args
        or func.value.keywords
    ):
        return False

    if (
        len(call.args) != 1
        or not isinstance(call.args[0], ast.Starred)
        or not isinstance(call.args[0].value, ast.Name)
        or call.args[0].value.id != args.vararg.arg
    ):
        return False

    forwarded = [
        item for item in call.keywords
        if item.arg is None
    ]

    if (
        len(forwarded) != 1
        or not isinstance(forwarded[0].value, ast.Name)
        or forwarded[0].value.id != args.kwarg.arg
        or any(
            item.arg not in {None, "elem_classes"}
            for item in call.keywords
        )
    ):
        return False

    # Permit only the observed elem_classes extraction
    # before forwarding the original constructor arguments.
    for statement in statements[:-1]:
        if (
            not isinstance(statement, ast.Assign)
            or len(statement.targets) != 1
            or not isinstance(statement.targets[0], ast.Name)
            or statement.targets[0].id in {
                args.vararg.arg, args.kwarg.arg,
                args.args[0].arg, "super"
            }
        ):
            return False

        value = statement.value

        if (
            not isinstance(value, ast.Call)
            or not isinstance(value.func, ast.Attribute)
            or value.func.attr != "pop"
            or not isinstance(value.func.value, ast.Name)
            or value.func.value.id != args.kwarg.arg
            or len(value.args) != 2
            or value.keywords
            or not isinstance(value.args[0], ast.Constant)
            or value.args[0].value != "elem_classes"
            or not isinstance(value.args[1], ast.List)
            or value.args[1].elts
        ):
            return False

    extracted = {
        statement.targets[0].id
        for statement in statements[:-1]
    }

    for keyword in call.keywords:
        if keyword.arg != "elem_classes":
            continue

        if not isinstance(keyword.value, ast.List):
            return False

        for item in keyword.value.elts:
            if isinstance(item, ast.Constant):
                if not isinstance(item.value, str):
                    return False
            elif isinstance(item, ast.Starred):
                if (
                    not isinstance(item.value, ast.Name)
                    or item.value.id not in extracted
                ):
                    return False
            else:
                return False

    return True


def passive_mixin(node):
    if not isinstance(node, ast.ClassDef):
        return False

    if node.bases or node.keywords or node.decorator_list:
        return False

    for statement in node.body:
        if isinstance(statement, ast.Pass):
            continue

        if (
            isinstance(statement, ast.Expr)
            and isinstance(statement.value, ast.Constant)
            and isinstance(statement.value.value, str)
        ):
            continue

        if (
            isinstance(statement, ast.FunctionDef)
            and not statement.name.startswith("__")
            and not statement.decorator_list
        ):
            continue

        return False

    return True


def button_subclasses(tree, scopes):
    """Recognize supported unconditional module-level subclasses."""
    recognized = {}

    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue

        declarations = scopes.root.bindings.get(node.name, [])

        if len(declarations) != 1:
            continue

        if not forwards_constructor(node):
            continue

        supported = False
        unsupported_base = False

        for base in node.bases:
            if isinstance(base, ast.Name):
                kind, definition, _ = scopes.binding(base.id, base)

                if kind == "gradio_button":
                    supported = True
                elif (
                    definition is not None
                    and recognized.get(base.id) is definition
                ):
                    supported = True
                elif (
                    passive_mixin(definition)
                    and definition in tree.body
                    and definition.lineno < node.lineno
                ):
                    continue
                else:
                    unsupported_base = True

            elif (
                isinstance(base, ast.Attribute)
                and base.attr == "Button"
                and isinstance(base.value, ast.Name)
                and scopes.resolve(base.value.id, base)
                == "gradio_module"
            ):
                supported = True
            else:
                unsupported_base = True

        if supported and not unsupported_base:
            recognized[node.name] = node

    return recognized


def literal_label(value, scopes, assignments):
    """Resolve a literal or a unique earlier literal assignment."""
    if isinstance(value, ast.Constant):
        return value

    if not isinstance(value, ast.Name):
        return None

    _, definition, _ = scopes.binding(value.id, value)

    if definition is None:
        return None

    if getattr(definition, "lineno", 0) >= value.lineno:
        return None

    return assignments.get(definition)


def literal_assignments(tree):
    result = {}

    statements = []

    for scope in ast.walk(tree):
        if isinstance(
            scope,
            (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef),
        ):
            statements.extend(scope.body)

    for node in statements:
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and isinstance(node.value, ast.Constant)
        ):
            result[node.targets[0]] = node.value

    return result
