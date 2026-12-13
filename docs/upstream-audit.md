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

## Disposable end-to-end workflow demonstration

In a separate clone of the pinned upstream revision, a deliberately seeded
CBPUT validation fixture supplied a symbol-only Gradio button with one
unambiguous supported effect: hide a panel whose explicit label is
“Details.” This fixture is not upstream application code and does not
resolve any of the 24 original findings.

The CLI proposed “Hide Details.” After exact-name approval it exported
a Git patch, then verified and applied it to a new disposable source copy
after exact-hash approval. The reviewed patch was also applied to the
seeded file in the separate clone after Git's application check. The
edited bytes matched both copies, and the ordinary strict scan went
from 25 to 24 findings across 136 files. All 24 original upstream
observations were identical; only the seeded finding disappeared. The
pinned audit checkout and all tracked upstream files stayed unchanged.

## Source-only follow-up on block voice playback

At the audited revision, the chapter editor creates a symbol-only
voice sample button for each reused slot. A JavaScript click handler
plays or pauses the slot's sample based on which sample is active.
The Python tooltip map includes these button IDs, and JavaScript
applies accessible names from that map. This makes an existing rendered
name plausible. The evidence does not establish whether the name
updates between play and pause. Verify the rendered name and action
in both states before treating this as a defect or generating an edit.

## Evidence checklist for the release candidate

1. Record the candidate package version, build identity, exact upstream
   revision, source scope, Python environment, and scan exit status.
   Use a clean disposable checkout. Retain JSON and SARIF separately
   and reconcile finding identities and scan errors. Keep the frozen
   benchmark and any functional-patch comparison separate.
2. For the block voice control, record the current block and visible
   slot, the selected synthetic voice sample, the rendered button's
   accessible name and role, and the playback state before and after
   each activation. Compare idle, playing, paused, ended, and another
   block taking over. Check keyboard activation and whether a reused
   slot retains the wrong name after pagination. Use only approved
   containment and disposable assets.
3. Withhold a correction if the rendered name already communicates the
   current action, the sample cannot play in containment, or source
   ownership and effects remain unresolved. If a stale name is
   reproduced, first locate the owner of the name and its state updates.
   Any proposed edit must preserve playback, focus, appearance, and
   unrelated blocks. Verify the result independently against the
   original via a dedicated contribution checkout.
4. Retain source, browser accessibility-tree, pointer and behavior
   records at their respective evidence levels. Require separate
   authorization before any hosted operation or upstream submission.

A source-only recheck of the pinned base and separate Block Reset fix
produced 24 equivalent findings and zero scan errors in each revision.
The unpacked CBPUT wheel also exported 24 SARIF results with
repository-relative locations for the pinned base. This recheck leaves
the fresh release-candidate audit and rendered validation outstanding.

## Play/Pause source comparison

The pinned upstream naming function reapplies a fixed Play label when the
chapter voice button's glyph changes to Pause. The separate collaborator
fork commit `db79f1f2ef8488eae1860a74de323552df6ee8e6` adds localized Pause
labels and selects the label from the glyph using the existing naming
and tooltip mechanism. The same change covers the general voice preview.
This fork change predates the CBPUT comparison.

An offline Node replay of the exact naming functions with a synthetic DOM
interface confirmed the baseline's fixed Play attribute. The fork's
function assigned Pause to the active button, restored Play when it was
inactive or remounted, and preserved an unrelated control's name.
The replay supplied glyph changes and invoked the observer callback.
Browser scheduling, Gradio mounting, playback, keyboard and pointer
activation, and the accessibility tree remain unverified.

Prefer the existing naming mechanism if the real-app evidence confirms
a defect. First compare the final audit revision with this fork change.
If that revision already gives both states adequate names, preserve it.
If a defect remains, require independently verified rendered evidence
and let CBPUT propose an edit only where its own source trace establishes
ownership and eligibility.

## Supervised Play/Pause validation

Contained Chromium 159.0.8154.59 verified the native button and active
playback on both the pinned upstream revision and the separate
contributor revision. On pinned upstream
`18ad1320181bb8d46f5a430212332d860f002397`, the browser continued to
expose “Play the selected voice” during playback, when activation
would pause it. On the contributor's
`db79f1f2ef8488eae1860a74de323552df6ee8e6`, the browser exposed
“Pause the selected voice” while the sample played and restored
“Play the selected voice” on pause or when another block took over.

Both revisions supported keyboard and pointer activation, with focus
on the action in the recorded activation samples. Actual media time
advanced, the active sample transferred to another block, and the
first slot on page two retained the appropriate behavior for Block 15.
The independent comparison used separate disposable stages and the
same synthetic document and voice sample. These observations cover
the tested browser, controls and states.

CBPUT's source review at the original button declaration returned
manual review with no proposed name. The existing contributor change
uses the application's naming mechanism, and the tested revision
already provides adequate names in these states. No duplicate naming
mechanism or generated edit was introduced. The contributor result
does not satisfy the separate CBPUT-generated correction requirement.

## Eligibility recheck for the pinned audit

The current recommendation and literal-edit checks were evaluated on
all 24 findings at the pinned upstream revision. Eighteen IDs appear in
the application's existing naming map, including the general Play
control. Map membership identifies a potential naming owner. Rendered
evidence determines whether each name is adequate. None of the 24
findings yielded an actionable name recommendation, and none passed
the direct, unconditional framework-import requirement for literal
label edits.

The four dialog proxies require source-to-rendered-action correlation
and remain outside the supported correction path. Block Reset has an
independent data-integrity correction; its naming needs separate
evaluation. The per-block Play/Pause deficiency has a verified
contributor correction on a separate revision. Other source-only
leads do not establish a rendered defect. CBPUT withheld correction
generation without widening eligibility, and the release gate remains
open. First use the final candidate's fresh upstream audit to find a
simpler eligible case before revisiting broader renderer work.

## Release-candidate audit on December 12, 2026

Read-only Git retrieval resolved upstream main to
`18ad1320181bb8d46f5a430212332d860f002397`, the same revision as the
previous pinned audit. The CBPUT wheel built from
`86e5f62e7ee71b33c1a2d0259db91405bde0f49e` reported version 0.2.0.
Its scan of a clean detached upstream checkout analyzed 135 source
files and reported 24 findings and zero scan errors. JSON and SARIF
each exited 1 for a completed scan with findings. SARIF reported
successful execution and all finding locations were repository-relative.

The source-only archive and clean Git checkout agreed with the prior
finding identities, including lines, columns, rule IDs, control IDs
and remediation status. The reviewed Gradio source fingerprint also
matched. The previous eligibility screen still applies to these
exact findings. No generated correction qualified, and no browser
run was needed to validate a generated patch. The existing contained
Play/Pause comparison remains separate from this audit.

Use one nominated source revision for final distribution checks and
the configured macOS, Linux and Windows matrix across Python 3.12,
3.13 and 3.14. Record per-platform test skips, especially for coordinated
transactions that require descriptor-relative file access. Preserve
the macOS browser evidence and local SARIF handoff separately from
hosted ingestion. The local build and audit are evidence for this
checkpoint. Reaudit the current upstream revision with the final
candidate before publication.

## December 13 final upstream eligibility investigation

The fresh upstream audit examined ebook2audiobook revision
`dcf8af18ab59c2f688f89a58822f75a577cabebe`.

The CBPUT source scan analyzed 135 Python files and reported
24 high-confidence unresolved source findings with zero scan errors.
JSON and SARIF exports completed successfully. Rendered verification
is required to determine which findings correspond to runtime defects.

The previously qualified generated Block Reset naming correction
applies to pinned application revision
`b3233585f570e50f58aa5e3600b1bfe36068eff0`.

The fresh upstream revision retains the repeated Reset control but
uses a changed nested naming-map structure and state-dependent
JavaScript naming mechanisms. The current bounded ownership proof
does not establish a unique eligible correction path.

CBPUT therefore withheld correction generation. No new patch,
approved transaction, corrected browser result or upstream
contribution is claimed for this revision.

A separate synthetic replay corroborated the page-aware functional
Reset behavior and existing Play/Pause naming transitions.
Fresh live browser qualification was not performed.

The pinned real-application qualification and fresh upstream
abstention are separate evidence records. Under the amended
roadmap, expansion into the unsupported nested naming structure
is not required for v0.2.0 publication.

Before the planned Reset accessibility contribution, establish
generalized ownership evidence, complete the required Möbius
qualification and independently validate the correction against
fresh upstream source.

This checkpoint supersedes earlier release-gate descriptions
where they conflict with the amended roadmap.

## Pinned Reset correction case study

Use the pinned application revision above as a separate test case.
Keep the source checkout clean and stage a disposable original and
candidate with matching dependencies, browser and synthetic EPUB.
A fresh checkout at the other revision is a separate eligibility
exercise and cannot reproduce this correction's source fingerprints.

1. In an isolated browser session, open preview with a synthetic
   EPUB containing distinct block text. Record the Reset button's
   native role and symbol-only name with tooltips enabled and
   disabled. Test Blocks 0 and 14, then Block 15 on the next page
   where the first physical button slot is reused. Use an
   independent database read to verify the original text and stable
   record IDs after reopening.
2. Bind those observations to the constructor, the existing
   button-name writer and the existing locale fallback. Generate
   the named correction using the bounded map planner. The edit
   adds a Reset family entry to the existing map and adds its
   English wording to the existing fallback table.
3. Review and approve the exact source and patch fingerprints.
   Apply only in a disposable copy and use the source differential
   to check for unrelated findings. Repeat native name, focus,
   pointer and keyboard checks, page and slot reuse, persistence,
   and the French interface's English fallback.
4. Compare protected pixels and pointer behavior with tooltips off.
   With tooltips on, check that the label, indicator, focus and
   activation remain available. The standard tooltip's overlap
   with blank header space was acceptable in the sampled conditions.
   Play and Reset shared a limitation where keyboard collapse left
   the tooltip visible until pointer exit after reopening.

The sampled Chromium comparison verified “Reset block text” and
preserved the expected Reset behavior and unrelated source findings.
The browser evidence is scoped to the pinned revision and sampled
states. It does not establish device-wide or screen reader usability.
