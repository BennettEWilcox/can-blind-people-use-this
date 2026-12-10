"""Validate contextual evidence against the frozen application benchmark."""
from pathlib import Path
from cbput.analyzers.python import parse_source, analyze_python
from cbput.analyzers.remediation_context import collect_control_context
from benchmarks.ebook2audiobook import main as baseline

def main():
    baseline()
    import sys
    root = Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else Path.home() / "cbput-benchmarks" / "ebook2audiobook"
    path = root / "after" / "gradio.py"
    tree = parse_source(path)
    contexts = [collect_control_context(tree, f) for f in analyze_python(tree, path) if f.remediation_status == "unresolved"]
    assert len(contexts) == 5 and all(c is not None for c in contexts)
    controls = {c.variable: c for c in contexts}
    expected = {"acc_reset_btn": 757, "gr_deletion_cancel_btn": 5526, "gr_deletion_confirm_btn": 5520, "gr_override_cancel_btn": 5314, "gr_override_confirm_btn": 5322}
    assert set(controls) == set(expected)
    for name, line in expected.items():
        c = controls[name]
        assert len(c.callbacks) == 1, name
        assert c.callbacks[0].line == line, name
        assert c.callbacks[0].definition_line is not None, name
        print(f"{name}: callback verified")
    cancel = controls["gr_deletion_cancel_btn"].callbacks[0]
    confirm = controls["gr_deletion_confirm_btn"].callbacks[0]
    assert cancel.expression == confirm.expression == "_click_gr_deletion"
    assert cancel.inputs_expression == "[gr_session, gr_voice_list, gr_custom_model_list, gr_audiobook_list]"
    assert confirm.inputs_expression == "[gr_session, gr_voice_list, gr_custom_model_list, gr_audiobook_list, gr_data_field_hidden]"
    assert cancel.defaults == confirm.defaults == (("method", "None"),)
    reset = controls["acc_reset_btn"]
    assert reset.callbacks[0].defaults == (("_i", "i"),)
    assert reset.element_id_expression == "f" + repr("block_reset_{i}")
    print("All five contextual benchmark controls verified.")

if __name__ == "__main__":
    main()
