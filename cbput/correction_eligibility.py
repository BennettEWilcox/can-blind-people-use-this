"""Conservative eligibility checks for direct Gradio label corrections."""
import ast
from cbput.analyzers.scope import ScopeIndex
from cbput.rules.gradio import has_readable_text

def eligible_label_node(tree, finding, imported_bindings=None):
    """Return a directly editable label and an eligibility explanation."""
    if finding.rule_id != "CBPUT-GR001" or finding.confidence != "high" or finding.remediation_status != "unresolved":
        return None, "Finding is not an eligible unresolved high-confidence Gradio finding."
    matches = [node for node in ast.walk(tree) if isinstance(node, ast.Call) and (node.lineno, node.col_offset + 1) == (finding.line, finding.column)]
    if len(matches) != 1:
        return None, "Unique constructor location not established."
    call = matches[0]
    scopes = ScopeIndex(tree, imported_bindings)
    func = call.func
    if not (isinstance(func, ast.Attribute) and func.attr == "Button" and isinstance(func.value, ast.Name) and scopes.resolve(func.value.id, func) == "gradio_module"):
        return None, "Direct Gradio module constructor not established."
    kind, origin, scope = scopes.binding(func.value.id, func)
    if not isinstance(origin, ast.Import) or origin not in tree.body or scope is not scopes.root:
        return None, "Direct unconditional module import required."
    if not any(alias.name == "gradio" and (alias.asname or alias.name) == func.value.id for alias in origin.names):
        return None, "Gradio import origin is not established."
    if (origin.lineno, origin.col_offset) >= (call.lineno, call.col_offset):
        return None, "Import must precede constructor."
    if any(isinstance(node, ast.ImportFrom) and any(alias.name == "*" for alias in node.names) for node in ast.walk(tree)):
        return None, "Wildcard imports require manual review."
    if any(isinstance(node, ast.Attribute) and isinstance(node.ctx, (ast.Store, ast.Del)) and isinstance(node.value, ast.Name) and node.value.id == func.value.id for node in ast.walk(tree)):
        return None, "Framework attribute mutation requires manual review."
    if len(call.args) > 1 or len({kw.arg for kw in call.keywords}) != len(call.keywords):
        return None, "Ambiguous constructor arguments require manual review."
    if any(isinstance(arg, ast.Starred) for arg in call.args) or any(kw.arg is None for kw in call.keywords):
        return None, "Expanded constructor arguments require manual review."
    keywords = {kw.arg: kw.value for kw in call.keywords}
    visible = keywords.get("visible")
    if visible is not None and not (isinstance(visible, ast.Constant) and visible.value is True):
        return None, "Control visibility requires manual review."
    classes = keywords.get("elem_classes")
    if classes is not None:
        empty_classes = (isinstance(classes, ast.Constant) and classes.value in (None, "")) or (isinstance(classes, (ast.List, ast.Tuple)) and not classes.elts)
        if not empty_classes:
            return None, "Custom CSS classes require visibility and layout review."
    identifier = keywords.get("elem_id")
    if identifier is not None:
        if not isinstance(identifier, ast.Constant) or not isinstance(identifier.value, str) or not identifier.value:
            return None, "Dynamic or unresolved element identifier requires manual review."
        element_id = identifier.value
        duplicates = [node for node in ast.walk(tree) if isinstance(node, ast.keyword) and node.arg == "elem_id" and isinstance(node.value, ast.Constant) and node.value.value == element_id]
        if len(duplicates) != 1:
            return None, "Element identifier is not unique."
        references = [node for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str) and node is not identifier and ("#" + element_id in node.value or node.value == element_id)]
        if references:
            return None, "Potential external control reference requires manual review."
    values = [kw.value for kw in call.keywords if kw.arg == "value"]
    if len(values) > 1 or (values and call.args):
        return None, "Ambiguous label arguments."
    label = values[0] if values else call.args[0] if call.args else None
    if not isinstance(label, ast.Constant) or not (label.value is None or isinstance(label.value, str)):
        return None, "Label is not a directly editable literal."
    if isinstance(label.value, str) and has_readable_text(label.value):
        return None, "Existing label contains readable text."
    return label, "Direct literal label is eligible for reviewable replacement."
