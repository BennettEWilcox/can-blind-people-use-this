"""Conservative static resolution of project-local Python imports."""

import ast

from cbput.analyzers.scope import ScopeIndex
from cbput.analyzers.components import button_subclasses


class ProjectImports:
    """Index discovered source modules without importing them."""

    def __init__(self, root, trees):
        self.modules = {}
        self.names = {}
        self.cache = {}
        self.active = set()
        self.ambiguous = set()

        for path, tree in trees.items():
            relative = path.relative_to(root)
            parts = list(relative.with_suffix("").parts)

            if parts[-1] == "__init__":
                parts.pop()

            if not parts or not all(
                part.isidentifier() for part in parts
            ):
                continue

            name = ".".join(parts)

            if name in self.modules:
                self.ambiguous.add(name)

            self.modules[name] = (path, tree)
            self.names[path] = name

    def module_name(self, path, node):
        if node.level == 0:
            return node.module or ""

        name = self.names.get(path)

        if name is None:
            return None

        package = name.split(".")

        if path.name != "__init__.py":
            package.pop()

        if node.level > len(package):
            return None

        if node.level > 1:
            package = package[:1-node.level]

        if node.module:
            package.extend(node.module.split("."))

        return ".".join(package)

    def exports(self, module):
        if (
            module in self.ambiguous
            or module in self.active
            or module not in self.modules
        ):
            return None

        if module in self.cache:
            return self.cache[module]

        if len(self.active) >= 32:
            return None

        self.active.add(module)

        try:
            path, tree = self.modules[module]
            names = self.bindings(path, tree)
            scopes = ScopeIndex(tree)
            declarations = scopes.root.bindings.get(
                "__all__", []
            )

            explicit = None

            if declarations:
                assignments = [
                    node for node in tree.body
                    if isinstance(node, ast.Assign)
                    and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Name)
                    and node.targets[0].id == "__all__"
                ]

                if (
                    len(declarations) == 1
                    and len(assignments) == 1
                    and isinstance(
                        assignments[0].value,
                        (ast.List, ast.Tuple),
                    )
                    and all(
                        isinstance(item, ast.Constant)
                        and isinstance(item.value, str)
                        for item in assignments[0].value.elts
                    )
                ):
                    explicit = {
                        item.value
                        for item in assignments[0].value.elts
                    }
                else:
                    return None

            # Reject obvious dynamic export-list mutation.
            for node in ast.walk(tree):
                if isinstance(node, ast.Name):
                    if (
                        node.id == "__all__"
                        and isinstance(node.ctx, ast.Load)
                    ):
                        return None

            result = (names, explicit)
            self.cache[module] = result
            return result

        finally:
            self.active.remove(module)

    def bindings(self, path, tree, with_origins=False):
        """Collect supported unconditional module-level imports."""
        names = {}
        origins = {}
        scopes = ScopeIndex(tree)

        def add(name, kind):
            origins[name] = node
            if name in names:
                names[name] = "ambiguous"
            else:
                names[name] = kind

        for node in tree.body:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    name = (
                        alias.asname
                        or alias.name.split(".")[0]
                    )

                    kind = "other"

                    if alias.name == "gradio":
                        if "gradio" not in self.modules:
                            kind = "gradio_module"

                    add(name, kind)

            elif isinstance(node, ast.ImportFrom):
                module = self.module_name(path, node)

                if module is None:
                    continue

                exported = self.exports(module)

                for alias in node.names:
                    if alias.name == "*":
                        if exported is None:
                            # Unknown export lists may include
                            # private as well as public names.
                            for name in list(names):
                                names[name] = "ambiguous"
                            continue

                        values, explicit = exported

                        selected = (
                            explicit
                            if explicit is not None
                            else {
                                name for name in values
                                if not name.startswith("_")
                            }
                        )

                        for name in selected:
                            add(
                                name,
                                values.get(name, "other"),
                            )

                    else:
                        kind = "other"

                        if (
                            module == "gradio"
                            and node.level == 0
                            and alias.name == "Button"
                            and module not in self.modules
                        ):
                            kind = "gradio_button"

                        elif exported is not None:
                            kind = exported[0].get(
                                alias.name, "other"
                            )

                        add(
                            alias.asname or alias.name,
                            kind,
                        )

        # Conditional wildcard imports may overwrite
        # otherwise established module-level bindings.
        direct_statements = set(tree.body)

        conditional_wildcards = [
            definition
            for _, definition in scopes.root.bindings.get("*", [])
            if definition not in direct_statements
        ]

        if conditional_wildcards:
            for name in names:
                if names[name] in {
                    "gradio_module", "gradio_button"
                }:
                    names[name] = "ambiguous"

        for name, bindings in scopes.root.bindings.items():
            if name == "*":
                continue

            if (
                len(bindings) != 1
                or not isinstance(
                    bindings[0][1],
                    (ast.Import, ast.ImportFrom),
                )
            ):
                names[name] = "other"

            elif name not in names:
                names[name] = "other"

        resolved_scopes = ScopeIndex(
            tree,
            {
                name: (kind, origins.get(name, tree))
                for name, kind in names.items()
            },
        )

        if not scopes.root.bindings.get("*"):
            for name, definition in button_subclasses(
                tree, resolved_scopes
            ).items():
                names[name] = "gradio_button"
                origins[name] = definition

        for scope in scopes.scopes:
            for name in scope.redirected:
                if name in names:
                    names[name] = "ambiguous"

        if with_origins:
            return {
                name: (kind, origins.get(name, tree))
                for name, kind in names.items()
            }

        return names

    def framework_bindings(self, path, tree):
        if path not in self.names:
            return {}

        return self.bindings(path, tree, with_origins=True)
