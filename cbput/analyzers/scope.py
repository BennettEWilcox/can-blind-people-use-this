"""Conservative Python lexical binding resolution."""

import ast
from dataclasses import dataclass, field


@dataclass(eq=False)
class Scope:
    node: ast.AST
    parent: "Scope | None" = None
    bindings: dict = field(default_factory=dict)
    redirected: set = field(default_factory=set)

    def bind(self, name, kind, node):
        self.bindings.setdefault(name, []).append(
            (kind, node)
        )


class ScopeIndex(ast.NodeVisitor):
    """Index lexical bindings without executing source."""

    def __init__(self, tree, imported_bindings=None):
        self.root = Scope(tree)
        self.current = self.root
        self.locations = {}
        self.scopes = [self.root]
        self.visit(tree)
        self.imported_bindings = imported_bindings or {}

        for name, binding in self.imported_bindings.items():
            if isinstance(binding, tuple):
                kind, origin = binding
            else:
                kind, origin = binding, tree

            existing = self.root.bindings.get(name, [])

            if not existing:
                self.root.bind(name, kind, origin)

            elif (
                len(existing) == 1
                and isinstance(
                    existing[0][1],
                    (ast.Import, ast.ImportFrom),
                )
            ):
                self.root.bindings[name] = [
                    (kind, existing[0][1])
                ]

    def visit(self, node):
        self.locations[node] = self.current
        return super().visit(node)

    def enter(self, node):
        previous = self.current
        self.current = Scope(node, previous)
        self.scopes.append(self.current)
        return previous

    def visit_Import(self, node):
        for alias in node.names:
            name = alias.asname or alias.name.split(".")[0]
            kind = (
                "gradio_module"
                if alias.name == "gradio"
                else "other"
            )
            self.current.bind(name, kind, node)

    def visit_ImportFrom(self, node):
        for alias in node.names:
            name = alias.asname or alias.name
            kind = (
                "gradio_button"
                if node.level == 0
                and node.module == "gradio"
                and alias.name == "Button"
                else "other"
            )
            self.current.bind(name, kind, node)

    def visit_Name(self, node):
        if isinstance(node.ctx, (ast.Store, ast.Del)):
            self.current.bind(node.id, "other", node)

    def visit_Global(self, node):
        self.current.redirected.update(node.names)

    def visit_Nonlocal(self, node):
        self.current.redirected.update(node.names)

    def bind_arguments(self, arguments):
        args = (
            arguments.posonlyargs
            + arguments.args
            + arguments.kwonlyargs
        )

        if arguments.vararg:
            args.append(arguments.vararg)

        if arguments.kwarg:
            args.append(arguments.kwarg)

        for arg in args:
            self.current.bind(arg.arg, "parameter", arg)

    def visit_FunctionDef(self, node):
        self.current.bind(node.name, "function", node)

        for decorator in node.decorator_list:
            self.visit(decorator)

        for default in (
            node.args.defaults + node.args.kw_defaults
        ):
            if default is not None:
                self.visit(default)

        previous = self.enter(node)
        self.bind_arguments(node.args)

        for statement in node.body:
            self.visit(statement)

        self.current = previous

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Lambda(self, node):
        for default in (
            node.args.defaults + node.args.kw_defaults
        ):
            if default is not None:
                self.visit(default)

        previous = self.enter(node)
        self.bind_arguments(node.args)
        self.visit(node.body)
        self.current = previous

    def visit_ClassDef(self, node):
        self.current.bind(node.name, "other", node)

        for expression in (
            node.decorator_list + node.bases + node.keywords
        ):
            self.visit(expression)

        previous = self.enter(node)

        for statement in node.body:
            self.visit(statement)

        self.current = previous

    def visit_ExceptHandler(self, node):
        if node.name:
            self.current.bind(node.name, "other", node)

        self.generic_visit(node)

    def visit_MatchAs(self, node):
        if node.name:
            self.current.bind(node.name, "other", node)

        self.generic_visit(node)

    def visit_MatchStar(self, node):
        if node.name:
            self.current.bind(node.name, "other", node)

    def visit_MatchMapping(self, node):
        if node.rest:
            self.current.bind(node.rest, "other", node)

        self.generic_visit(node)

    def visit_comprehension_scope(self, node):
        generators = node.generators

        if not generators:
            return

        self.visit(generators[0].iter)
        previous = self.enter(node)

        for index, generator in enumerate(generators):
            if index:
                self.visit(generator.iter)

            self.visit(generator.target)

            for condition in generator.ifs:
                self.visit(condition)

        if isinstance(node, ast.DictComp):
            self.visit(node.key)
            self.visit(node.value)
        else:
            self.visit(node.elt)

        self.current = previous

    visit_ListComp = visit_comprehension_scope
    visit_SetComp = visit_comprehension_scope
    visit_DictComp = visit_comprehension_scope
    visit_GeneratorExp = visit_comprehension_scope

    def binding(self, name, node):
        """Return binding kind, defining node and lexical scope."""
        scope = self.locations.get(node)

        if scope is None:
            return "ambiguous", None, None

        if any(
            name in item.redirected
            for item in self.scopes
        ):
            return "ambiguous", None, None

        while scope is not None:
            if name in scope.bindings:
                bindings = scope.bindings[name]

                if len(bindings) != 1:
                    return "ambiguous", None, scope

                kind, definition = bindings[0]

                if (
                    kind in {"gradio_module", "gradio_button"}
                    and getattr(definition, "lineno", 0)
                    > getattr(node, "lineno", 0)
                ):
                    return "ambiguous", None, scope

                return kind, definition, scope

            parent = scope.parent

            while (
                parent is not None
                and isinstance(parent.node, ast.ClassDef)
            ):
                parent = parent.parent

            scope = parent

        return "unbound", None, None

    def resolve(self, name, node):
        """Return binding kind, or an explicit uncertainty."""
        return self.binding(name, node)[0]
