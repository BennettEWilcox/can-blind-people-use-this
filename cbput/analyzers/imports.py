"""Conservative static resolution of project-local Python imports."""

import ast

from cbput.analyzers.constructor_guard import safe_references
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

    def framework_module_proof(self, path, node):
        """Return source files needed to prove an unambiguous Gradio module receiver.

        For a wildcard re-export, include the exporting module and any local
        modules whose explicit export list rules out a competing binding.
        This tuple describes binding only. Include framework_import_scope
        and project membership when validating freshness.
        """
        if not isinstance(node, ast.Name) or path not in self.names:
            return None
        tree = self.modules[self.names[path]][1]
        scopes = ScopeIndex(tree, self.framework_bindings(path, tree))
        kind, origin, scope = scopes.binding(node.id, node)
        if kind != "gradio_module" or scope is not scopes.root or origin not in tree.body:
            return None
        if "gradio" in self.modules or "gradio" in self.ambiguous:
            return None
        proof = self._framework_module_dependencies(path, node.id, origin, ())
        if proof is None:
            return None
        read_set = self.framework_import_scope(proof)
        if read_set is None:
            return None
        for dependency in read_set:
            imported = self.modules[self.names[dependency]][1]
            bindings = self.framework_bindings(dependency, imported)
            # A wildcard and a later explicit import may collide. The
            # ambiguous final binding does not erase the imported alias.
            for statement in ast.walk(imported):
                if not isinstance(statement, ast.ImportFrom):
                    continue
                exports = self.exports(self.module_name(dependency, statement))
                if exports is None:
                    continue
                for item in statement.names:
                    kind = exports[0].get(item.name)
                    if kind in {"gradio_module", "gradio_button"}:
                        bindings[item.asname or item.name] = (kind, statement)
            if not safe_references(imported, bindings):
                return None
        return proof

    def framework_import_scope(self, proof):
        """Local side-effect read set in addition to the binding chain.

        Callers must fingerprint the project inventory as well as these sources
        since a new local file can change import resolution.
        """
        pending = list(proof)
        seen = set()
        while pending:
            path = pending.pop()
            if path in seen:
                continue
            seen.add(path)
            if self.names[path] in self.ambiguous:
                return None
            tree = self.modules[self.names[path]][1]
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    targets = [item.name for item in node.names]
                elif isinstance(node, ast.ImportFrom):
                    base = self.module_name(path, node)
                    if not base:
                        continue
                    targets = [base] + [f"{base}.{a.name}" for a in node.names if a.name != "*"]
                else:
                    continue
                for target in targets:
                    parts = target.split(".")
                    for end in range(1, len(parts) + 1):
                        module = ".".join(parts[:end])
                        if module in self.modules:
                            pending.append(self.modules[module][0])
        return tuple(sorted(seen))

    def _framework_module_dependencies(self, path, name, origin, visited):
        if path in visited or len(visited) >= 8:
            return None
        tree = self.modules[self.names[path]][1]
        dependencies = {path}
        for node in ast.walk(tree):
            if (not isinstance(node, ast.ImportFrom) or node is origin
                    or not any(alias.name == "*" for alias in node.names)):
                continue
            module = self.module_name(path, node)
            exported = self.exports(module)
            if (node not in tree.body or exported is None or exported[1] is None
                    or name in exported[1]):
                return None
            dependencies.add(self.modules[module][0])

        if isinstance(origin, ast.Import):
            if not any(alias.name == "gradio" and (alias.asname or alias.name) == name
                       for alias in origin.names):
                return None
            return tuple(sorted(dependencies))

        if not isinstance(origin, ast.ImportFrom) or [alias.name for alias in origin.names] != ["*"]:
            return None
        module = self.module_name(path, origin)
        exported = self.exports(module)
        if exported is None or exported[0].get(name) != "gradio_module":
            return None
        source_path, source_tree = self.modules[module]
        _, source_origin = self.framework_bindings(source_path, source_tree).get(name, (None, None))
        if source_origin not in source_tree.body:
            return None
        upstream = self._framework_module_dependencies(source_path, name, source_origin, (*visited, path))
        if upstream is None:
            return None
        return tuple(sorted(dependencies.union(upstream)))
