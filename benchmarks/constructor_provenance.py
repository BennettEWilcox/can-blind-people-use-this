"""Run with python -m benchmarks.constructor_provenance PATH_TO_LOCAL_GIT_REPO."""

import argparse
import ast
import hashlib
from pathlib import Path
import subprocess
from types import SimpleNamespace

from cbput.analyzers.imports import ProjectImports
from cbput.correction_eligibility import eligible_label_node

REVISION = "b3233585f570e50f58aa5e3600b1bfe36068eff0"


def check(root):
    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", "-C", root, *args])

    # Read commit bytes even when a sparse checkout omits tracked sources.
    paths = git("ls-tree", "-rz", "--name-only", REVISION).decode().split("\0")
    sources = {root / p: git("show", f"{REVISION}:{p}") for p in paths if p.endswith(".py")}
    trees = {path: ast.parse(data, filename=str(path)) for path, data in sources.items()}
    app = root / "lib/gradio.py"
    call, = [node for node in ast.walk(trees[app]) if isinstance(node, ast.Call)
             and node.lineno == 736 and ast.unparse(node.func) == "gr.Button"]
    elem_id, = [kw.value for kw in call.keywords if kw.arg == "elem_id"]
    if ast.unparse(elem_id) != "f'block_reset_{i}'":
        raise AssertionError("Pinned Reset declaration changed")
    index = ProjectImports(root, trees)
    proof = index.framework_module_proof(app, call.func.value)
    expected = tuple(root / "lib" / name for name in ("__init__.py", "core.py", "gradio.py"))
    if proof != expected:
        raise AssertionError(f"Expected {expected}, got {proof}")
    finding = SimpleNamespace(rule_id="CBPUT-GR001", confidence="high",
                              remediation_status="unresolved", line=call.lineno,
                              column=call.col_offset + 1)
    edit, reason = eligible_label_node(trees[app], finding, index.framework_bindings(app, trees[app]))
    if edit is not None or reason != "Direct unconditional module import required.":
        raise AssertionError(f"Unexpected literal gate result: {reason}")
    print("Direct literal edit refused.", len(index.framework_import_scope(proof)), "guard files")
    print(REVISION, len(sources), "Python sources")
    for path in proof:
        print(hashlib.sha256(sources[path]).hexdigest(), path.relative_to(root))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    check(parser.parse_args().root.resolve())
