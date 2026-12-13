"""Bounded locale-table provenance and explicit default fallback evidence."""

import ast
from dataclasses import dataclass
import re

from cbput.analyzers.imports import ProjectImports
from cbput.analyzers.scope import ScopeIndex
from cbput.naming_ownership import NamingOwner


@dataclass(frozen=True)
class LocaleFallbackProof:
    locale: str
    target_file: str
    target_sha256: str
    insert_at: int
    missing_key: str
    supported_locales: tuple[str, ...]


def _assignment(tree, name):
    # A single unconditional binding suffices; later or conditional stores do not.
    stores = ScopeIndex(tree).root.bindings.get(name, ())
    if len(stores) != 1:
        return None
    for node in tree.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name) and node.targets[0].id == name):
            return node.value
    return None


def _definition(imports, path, name):
    seen = set()
    for _ in range(8):
        if path in seen or path not in imports.names:
            return None
        seen.add(path)
        tree = imports.modules[imports.names[path]][1]
        value = _assignment(tree, name)
        if value is not None:
            if ScopeIndex(tree).root.bindings.get("*"):
                return None
            return path, tree, value
        kind, origin = imports.framework_bindings(path, tree).get(name, (None, None))
        if kind in (None, "ambiguous") or not isinstance(origin, ast.ImportFrom) or origin not in tree.body:
            return None
        module = imports.module_name(path, origin)
        exported = imports.exports(module)
        if (exported is None or exported[0].get(name) in (None, "ambiguous")
                or (exported[1] is not None and name not in exported[1])):
            return None
        if not any(item.asname is None and item.name in {"*", name} for item in origin.names):
            return None
        for candidate in ast.walk(tree):
            if (not isinstance(candidate, ast.ImportFrom) or candidate is origin
                    or not any(alias.name == "*" for alias in candidate.names)):
                continue
            elsewhere = imports.exports(imports.module_name(path, candidate))
            if elsewhere is None or elsewhere[1] is None or name in elsewhere[1]:
                return None
        path = imports.modules[module][0]
    return None


def _default_lookup(tree, constructor):
    if (not isinstance(constructor, ast.Call) or not isinstance(constructor.func, ast.Name)
            or constructor.keywords or len(constructor.args) != 1):
        return None
    default, = constructor.args
    if (not isinstance(default, ast.Subscript) or not isinstance(default.value, ast.Name)
            or not isinstance(default.slice, ast.Constant) or not isinstance(default.slice.value, str)):
        return None
    table, locale = default.value.id, default.slice.value
    classes = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == constructor.func.id]
    if (len(classes) != 1 or classes[0].decorator_list or classes[0].keywords
            or len(ScopeIndex(tree).root.bindings.get(constructor.func.id, ())) != 1
            or ScopeIndex(tree).resolve("dict", classes[0]) != "unbound"
            or [ast.unparse(base) for base in classes[0].bases] != ["dict"]
            or len(classes[0].body) != 1):
        return None
    method, = classes[0].body
    if (not isinstance(method, ast.FunctionDef) or method.name != "__getitem__" or method.decorator_list
            or len(method.body) != 2 or len(method.args.args) != 2 or method.args.defaults
            or method.args.posonlyargs or method.args.kwonlyargs or method.args.vararg or method.args.kwarg):
        return None
    assign, returned = method.body
    if (not isinstance(assign, ast.Assign) or len(assign.targets) != 1
            or not isinstance(assign.targets[0], ast.Name) or not isinstance(returned, ast.Return)):
        return None
    row = assign.targets[0].id
    key = method.args.args[1].arg
    lookup = assign.value
    if (not isinstance(lookup, ast.Call) or len(lookup.args) != 2 or lookup.keywords
            or ast.dump(lookup.func) != ast.dump(ast.parse(f"{table}.get", mode="eval").body)
            or ast.dump(lookup.args[1]) != ast.dump(default)):
        return None
    context = lookup.args[0]
    if (not isinstance(context, ast.Call) or context.args or context.keywords
            or not isinstance(context.func, ast.Attribute) or context.func.attr != "get"
            or not isinstance(context.func.value, ast.Name)):
        return None
    selector = _assignment(tree, context.func.value.id)
    if (not isinstance(selector, ast.Call) or not isinstance(selector.func, ast.Name)
            or selector.func.id != "ContextVar"
            or not any(isinstance(node, ast.ImportFrom) and node.module == "contextvars"
                       and any(item.name == "ContextVar" and item.asname is None for item in node.names)
                       for node in tree.body)
            or len(ScopeIndex(tree).root.bindings.get("ContextVar", ())) != 1):
        return None
    expected = ast.parse(f"{row}[{key}] if {key} in {row} else {table}[{locale!r}].get({key}, {key})",
                         mode="eval").body
    if ast.dump(returned.value) != ast.dump(expected):
        return None
    return table, locale


def _locale_modules(tree, table):
    source = _assignment(tree, table)
    if not isinstance(source, ast.DictComp) or len(source.generators) != 1:
        return None
    loop, = source.generators
    if (loop.ifs or loop.is_async or not isinstance(loop.target, ast.Name)
            or not isinstance(source.key, ast.Name) or source.key.id != loop.target.id
            or not isinstance(loop.iter, ast.Name)):
        return None
    values = _assignment(tree, loop.iter.id)
    if not isinstance(values, (ast.List, ast.Tuple)) or not 1 <= len(values.elts) <= 64:
        return None
    if not all(isinstance(item, ast.Constant) and isinstance(item.value, str)
               and re.fullmatch(r"[A-Za-z0-9_]+", item.value) for item in values.elts):
        return None
    locales = tuple(item.value for item in values.elts)
    if len(locales) != len(set(locales)):
        return None
    if not isinstance(source.value, ast.Attribute):
        return None
    call = source.value.value
    if (not isinstance(call, ast.Call) or len(call.args) != 1 or call.keywords
            or ast.unparse(call.func) != "importlib.import_module"
            or len(ScopeIndex(tree).root.bindings.get("importlib", ())) != 1
            or not any(isinstance(node, ast.Import)
                       and any(item.name == "importlib" and item.asname is None for item in node.names)
                       for node in tree.body)):
        return None
    expression, = call.args
    if not isinstance(expression, ast.JoinedStr) or len(expression.values) != 2:
        return None
    prefix, tail = expression.values
    if (not isinstance(prefix, ast.Constant) or not isinstance(prefix.value, str)
            or not isinstance(tail, ast.FormattedValue) or not isinstance(tail.value, ast.Name)
            or tail.value.id != loop.target.id or tail.conversion != -1 or tail.format_spec is not None):
        return None
    return locales, prefix.value, source.value.attr


def prove_locale_fallback(snapshot, ownership, new_key):
    """Prove a supported explicit locale fallback for a new, unused key."""
    if ownership.owner is not NamingOwner.EXISTING_MAP or not isinstance(new_key, str) or not new_key.strip():
        return None
    if new_key in ownership.existing_keys:
        return None
    sources = {snapshot.root / item.file: item for item in snapshot.sources}
    app = snapshot.root / ownership.source_file
    if app not in sources or sources[app].fingerprint != ownership.source_sha256:
        return None
    trees = {file: ast.parse(source.content, filename=source.file) for file, source in sources.items()}
    imports = ProjectImports(snapshot.root, trees)
    definition = _definition(imports, app, ownership.locale_table)
    if definition is None:
        return None
    _, tree, constructor = definition
    lookup = _default_lookup(tree, constructor)
    if lookup is None:
        return None
    table, fallback = lookup
    modules = _locale_modules(tree, table)
    if modules is None:
        return None
    locales, prefix, name = modules
    if fallback not in locales:
        return None
    proof = None
    for locale in locales:
        module = prefix + locale
        if module not in imports.modules or module in imports.ambiguous:
            return None
        path, locale_tree = imports.modules[module]
        mapping = _assignment(locale_tree, name)
        if not isinstance(mapping, ast.Dict) or len(locale_tree.body) != 1:
            return None
        try:
            entries = ast.literal_eval(mapping)
        except (ValueError, TypeError, SyntaxError):
            return None
        if (len(entries) != len(mapping.keys) or new_key in entries
                or any(not isinstance(key, str) or not isinstance(value, str) for key, value in entries.items())):
            return None
        if locale == fallback:
            source = sources[path]
            lines = source.content.splitlines(keepends=True)
            insert = sum(map(len, lines[:mapping.lineno - 1])) + mapping.col_offset + 1
            if source.content[insert - 1:insert] != b"{":
                return None
            proof = LocaleFallbackProof(fallback, source.file, source.fingerprint, insert, new_key, locales)
    return proof
