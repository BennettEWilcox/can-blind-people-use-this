# Fresh upstream ebook2audiobook source audit

The upstream default branch was inspected at
18ad1320181bb8d46f5a430212332d860f002397 on December 10, 2026. Its head
records the merge of the accessible naming contribution. This is a
separate revision from the frozen after snapshot.
[Upstream revision](https://github.com/DrewThomasson/ebook2audiobook/commit/18ad1320181bb8d46f5a430212332d860f002397)

A disposable shallow checkout stayed clean. The audit read source with
CBPUT and did not import or start ebook2audiobook. The audited
lib/gradio.py SHA-256 is
c5f269c56e3705e9a3f54eba411500ed138c1545b5a02dadbc5b3a8af9abf02b.

## Source results

- 135 Python files discovered and analyzed, with zero scan errors.
- 24 high-confidence source pattern findings in lib/gradio.py. All 24
  were unresolved by the scanner's existing naming-evidence detector.
- The independent local SARIF export contained the same 24 findings.
  No report was transmitted.
- The name assessment requested review for 22 findings and abstained on
  two. It supplied no replacement names.

Upstream JavaScript at lines 4139 through 4158 applies accessible names
using an entry map and an observed DOM update. This is a source observation
outside the scanner's recognized evidence at this revision. The 24
findings require manual investigation and do not establish 24 defects.
The verification gap is particularly important for controls that receive
labels through that JavaScript.

## Five related controls in the upstream checkout

| Control | Source location | Follow-up before a correction |
| --- | --- | --- |
| Block reset | lib/gradio.py line 736 | Verify the active block, rendered name, and keyboard action. |
| Deletion cancel | lib/gradio.py line 799 | Resolve the modal click-forwarding template, then verify which rendered element cancels and what it preserves. |
| Deletion confirm | lib/gradio.py line 800 | Verify the rendered trigger, the value bound to the shared callback, and the effect on one disposable target. |
| Override cancel | lib/gradio.py line 802 | Verify that the intended operation is preserved and where focus returns. |
| Override confirm | lib/gradio.py line 803 | Verify the target, state transition, and actual rendered semantics. |

All five were referred for review. The four modal registrations had both
click-forwarding clues and HTML output relationships. No upstream
correction was prepared or applied because rendered and behavioral
evidence remains unavailable.

## Reproduction

From a CBPUT checkout with its existing virtual environment, point the
scanner at a separate clean checkout pinned to the commit above:

    PYTHONDONTWRITEBYTECODE=1 PYTHONWARNINGS=error .venv/bin/python -B -W error -m cbput scan /path/to/upstream-checkout --format json

The same source scan can be exported using `--format sarif`. Report
generation with findings exits 1. Keep results from other revisions
separate from this checkpoint.
