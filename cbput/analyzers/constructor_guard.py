"""Bounded syntax checks used only for Gradio constructor provenance."""

import ast


def _read_only(node, parents):
    """Accept direct calls and simple type annotations, never stored references."""
    parent = parents.get(node)
    while isinstance(parent, ast.Attribute):
        if not isinstance(parent.ctx, ast.Load) or parent.attr.startswith("__"):
            return False
        node, parent = parent, parents.get(parent)
    return (
        (isinstance(parent, ast.Call) and parent.func is node)
        # A native progress subclass reads its base. Do not generalize
        # this exception to constructor aliases or arbitrary bases.
        or (isinstance(parent, ast.ClassDef) and node in parent.bases
            and isinstance(node, ast.Attribute) and node.attr == "Progress"
            and isinstance(node.value, ast.Name))
        or (isinstance(parent, ast.arg) and parent.annotation is node)
        or (isinstance(parent, (ast.FunctionDef, ast.AsyncFunctionDef))
            and parent.returns is node)
    )


def _membership(node, parents):
    call = parents.get(node)
    test = parents.get(call)
    return (isinstance(call, ast.Call) and call.func is node
            and not call.args and not call.keywords
            and isinstance(test, ast.Compare) and test.comparators == [call]
            and isinstance(test.ops[0], (ast.In, ast.NotIn))
            and isinstance(test.left, ast.Constant) and isinstance(test.left.value, str))


def safe_references(tree, bindings):
    """Check other aliases too, since imports share the same framework objects."""
    modules = {name for name, (kind, _) in bindings.items() if kind == "gradio_module"}
    symbols = {name for name, (kind, _) in bindings.items() if kind == "gradio_button"}
    dangerous = {"globals", "locals", "vars", "eval", "exec"}
    builtins = {"__builtins__"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for item in node.names:
                name = item.asname or item.name.split(".")[0]
                if item.name.split(".")[0] == "gradio":
                    modules.add(name)
                if item.name == "builtins":
                    builtins.add(name)
        elif isinstance(node, ast.ImportFrom) and not node.level:
            if node.module == "builtins" and any(i.name in dangerous for i in node.names):
                return False
            if (node.module or "").split(".")[0] == "gradio":
                if any(i.name == "*" for i in node.names):
                    return False
                symbols.update(i.asname or i.name for i in node.names)

    parents = {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id in {"getattr", "setattr", "delattr"}
                and len(node.args) >= 2 and isinstance(node.args[1], ast.Constant)
                and node.args[1].value in {"__globals__", "__annotations__", "__all__"}):
            return False
        if isinstance(node, ast.Attribute) and node.attr in {"__globals__", "__annotations__"}:
            return False
        if not isinstance(node, ast.Name):
            continue
        parent = parents.get(node)
        if node.id in modules or node.id in symbols:
            if not isinstance(node.ctx, ast.Load):
                return False
            if node.id in modules and not isinstance(parent, ast.Attribute):
                return False
            if not _read_only(node, parents):
                return False
        if node.id == "__annotations__":
            return False
        if node.id in builtins:
            if not isinstance(parent, ast.Attribute) or parent.attr in dangerous:
                return False
        if node.id in dangerous:
            if node.id == "vars" and isinstance(parent, ast.Call) and parent.func is node and parent.args:
                continue
            if node.id in {"eval", "exec"} or not _membership(node, parents):
                return False
    return True
