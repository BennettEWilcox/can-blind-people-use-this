"""Conservative eligibility checks for direct Gradio label corrections."""
import ast
from cbput.analyzers.scope import ScopeIndex
from cbput.rules.gradio import has_readable_text

def eligible_label_node(tree, finding):
    """Return a directly editable label and an eligibility explanation."""
    if finding.rule_id != "CBPUT-GR001" or finding.confidence != "high" or finding.remediation_status != "unresolved":
        return None, "Finding is not an eligible unresolved high-confidence Gradio finding."
    matches = [node for node in ast.walk(tree) if isinstance(node, ast.Call) and (node.lineno, node.col_offset + 1) == (finding.line, finding.column)]
    if len(matches) != 1:
        return None, "Unique constructor location not established."
    call = matches[0]
    scopes = ScopeIndex(tree)
    func = call.func
    if not (isinstance(func, ast.Attribute) and func.attr == "Button" and isinstance(func.value, ast.Name) and scopes.resolve(func.value.id, func) == "gradio_module"):
        return None, "Direct Gradio module constructor not established."
    if any(isinstance(arg, ast.Starred) for arg in call.args) or any(kw.arg is None for kw in call.keywords):
        return None, "Expanded constructor arguments require manual review."
    values = [kw.value for kw in call.keywords if kw.arg == "value"]
    if len(values) > 1 or (values and call.args):
        return None, "Ambiguous label arguments."
    label = values[0] if values else call.args[0] if call.args else None
    if not isinstance(label, ast.Constant) or not (label.value is None or isinstance(label.value, str)):
        return None, "Label is not a directly editable literal."
    if isinstance(label.value, str) and has_readable_text(label.value):
        return None, "Existing label contains readable text."
    return label, "Direct literal label is eligible for reviewable replacement."
