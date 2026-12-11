# Frozen ebook2audiobook accessibility triage

Investigated December 11, 2026 on frozen application revision
`86fb20825155265411f8314bc85cdf2cf0ad9f10` with Gradio 6.32.0.
The owner-led VoiceOver diagnostic used Chrome 158.0.8127.109 in a
contained session with synthetic input. The source audit used the same
frozen source. Raw logs and session data remain private.

## Observed user impact

- Deletion Cancel and Confirm both announced “group.” The tested Tab,
  Shift-Tab and VoiceOver navigation paths left the dialog choices.
  Pointer Cancel preserved its synthetic target. Pointer Confirm removed
  only its intended synthetic WAV and the neighbor was unchanged.
- Override Cancel and Confirm also announced “group.” The tested keyboard
  paths reached an arrow-named stop or other interface controls.
  Pointer Cancel closed the warning without spoken feedback and its
  resume marker was preserved. Override Confirm was observation-only.
- Block Reset announced the circular-arrow symbol and its button role.
  Tab and Shift-Tab reached it. Keyboard activation announced “working”
  and restored the first synthetic block.
- The tested controls had adequate hover recognition across their
  visible boundaries in unobstructed states. Preserve that coverage.
  During scrolling, an audiobook-list bar covered part of the override
  warning. The effect on hit testing and spoken recognition in the
  overlapped area was not measured.
- The upload remove control announced “image” and removed the synthetic
  upload on pointer activation. Its keyboard path was not tested.

The observations establish practical problems in this session. They are
separate from automated browser semantics, source evidence, and full
screen reader validation. The release gates and correction eligibility
rules are unchanged.

## Modal architecture and separation of causes

- **Rendering and routing.** `lib/gradio.py:813` declares a shared
  `gr.HTML` output. The renderer at lines 996–1040 inserts a fixed
  overlay and warning text. Deletion and override render click-only
  glyph `div` elements. A separate branch returns a wait spinner.
  The choices construct selectors from a state value and call
  `document.querySelector(...).click()` on the corresponding Gradio
  proxies. The same deletion callback receives different inputs for
  Cancel and Confirm; the latter additionally receives a hidden method
  value. Override Cancel closes the output and clears the pending
  override; Confirm can advance the conversion event chain.
- **Semantics and focus.** The generated overlay has no native dialog
  semantics or associated dialog name. Its visible choices have no
  button role or native keyboard activation. The four proxy buttons
  remain rendered and `hide-elem` positions them at a negative stack
  level. That rule does not remove focusability. Earlier Chromium
  evidence found all four in sequential focus order. The overlay
  markup has no focus entry, containment, restoration or background
  inertness. Backend component enable/disable updates do not establish
  that the entire background is unavailable during a warning. This
  explains why changing paint order alone cannot repair keyboard
  operation.
- **Paint and scrolling.** `lib/header.css:754–790` gives the local
  overlay fixed positioning and z-index 9999. Its wrapper rule points
  to `#custom-gr-modal-container`, which is not assigned by this
  `gr.HTML` declaration, and a separate glass mask uses the same
  stack level. The app's audiobook-row rule sets height without an
  explicit stacking level. The local z-index cannot establish ordering
  across ancestor stacking contexts or rule out clipping. The exact
  occluding node, scroll owner, containing block and stacking-context
  chain remain unmeasured. The source does not establish a shared
  immediate cause for paint overlap and keyboard escape. They are
  separate symptoms of an overlay that does not implement a complete
  modal interaction.
- **Safe direction.** Compare native `dialog.showModal()` and a
  portalled overlay in a synthetic fixture before any generator work.
  Require a named container, native named buttons, deliberate entry
  focus, background isolation and focus restoration. Define Escape
  behavior explicitly and never map it to confirmation. Preserve
  distinct wait and destructive states. If proxies are made inert,
  keep them outside any altered subtree that would break delivery.
  Earlier synthetic Gradio evidence verified explicit programmatic
  forwarding with inert proxies. Real-app routing still needs
  independent verification for any generated correction.

A reusable component-level analysis can detect an overlay lifecycle and
track role and name ownership, keyboard reachability, hiding versus
inertness, and forwarding target uniqueness independently. For paint,
capture the actual scroll owner, ancestor style and clipping chains,
overlap rectangles and `elementsFromPoint` results in the same
viewport state alongside accessibility and focus evidence. Exercise
scroll, keyboard navigation, Enter and Space, close and remount,
single-event delivery, and unrelated controls. Apply component-wide
fixes only after proving which variant and instances they affect.
The bounded nested-renderer extension remains deferred.

## Simpler correction candidates

### Block Reset

A fresh disposable checkout reproduced 23 source findings. The naming
recommendation and direct label generators both returned manual review
with zero edits. The direct gate first stopped on missing unconditional
Gradio module provenance. The app uses a wildcard import. The loop
also creates dynamic IDs and a custom class. A literal visible-text
replacement would remove the glyph used by the icon mapper, potentially
changing appearance. A separate accessible-name edit would have to
preserve the glyph, native semantics, every rendered instance, and
existing focus and callback behavior.

A source-only check isolated the exact `_populate_page` and
`_click_reset_block` functions with stubbed state and 16 distinct
blocks. The application renders page 1's first slot as Block 15 but
its reset callback captures slot index 0. The isolated reset returned
Original 0 for that instance, while page 0 correctly returned Original
0. This reproduces a source-level page-to-slot mismatch. Later-page
behavior has not been verified in a browser. Keep a naming-only change
withheld until the index mapping and behavior for page transitions have
been established. Adding a clearer name would otherwise promise behavior
that might fail on later pages.

### Upload Remove

No finding was produced at the source `gr.File` constructor. The app
declares the uploader, references a framework-generated clear button in
CSS, and observes file changes through its Gradio callback. The installed
Gradio 6.32.0 component registry maps `file` to a frontend bundle with
a native row remove button named “Remove this file.” A similarly named
button from a different bundle belongs to `multimodaltextbox` and does
not explain the ebook uploader. The File bundle also dispatches clear
and delete events. This identifies the framework source candidate, but
does not establish which node VoiceOver reported as “image” or whether
a descendant or separate path owned the spoken name. Gradio's Python
File API exposes no per-remove accessible-name argument. Editing the
component label or the installed package would target an unverified
source. First correlate the exact hit-tested node, accessibility-tree
node, frontend component variant and clear/delete callback in a
contained fixture.

No eligible generated correction was produced or applied. Earlier
hand-authored prototypes and original-app behavioral evidence remain
separate.

## Contained browser follow-up

The automated follow-up prepared a synthetic 16-chapter EPUB and
independent browser cases for pagination, override overlap, and upload
removal. The preserved host containment profile was rejected with
`sandbox-exec: sandbox_apply: Operation not permitted` from the engineering
execution environment. The launch stopped before the application became
ready or Chromium started. Keep the same restrictions on a runner that
can apply the profile. No browser result is inferred from preflight.

### Functional defect confirmed in source replay

With 31 distinct synthetic blocks, the source replay used the actual
registered Reset lambda and the frozen page navigation, render, reset
and save functions. The first row of pages 0, 1 and 2 showed Block 0,
Block 15 and Block 30 respectively. All three Reset invocations returned
original Block 0 text. Feeding that result to the frozen save function
wrote it into the current Block 30 state while preserving the stored
original Block 30 text. This establishes a functional data-mapping defect
in the isolated source path, with browser reproduction still pending.
It is distinct from the accessible-name deficiency observed on Block 0.

A small framework-neutral next step is to compare how a paged component
binds displayed rows, local widget slots and callback arguments. Require
the same global record identity at render time, activation and persistence.
Exercise the first page, later pages, a partial page and page transitions.
A naming change cannot resolve the index mismatch.

### Unverified overlap and Upload Remove identity

The browser probe records intersection points, actionable centers and
insets, hit-test stacks, actual scroll candidates and computed ancestor
properties. It compares warning accessibility snapshots before and after
scrolling. It never activates Override Confirm. The responsible occluding
element, stacking context, scroll owner, blocked pointer points, and
accessibility-tree effect remain unknown. The reported visual overlap
and established keyboard problem remain separate findings.

The version-pinned Gradio File bundle's named row button removes a row
from state and emits delete followed by change in source replay. A
separate clear path sets the value to null and emits change followed by
clear. In the application, the File component's change handler owns the
subsequent application update. Neither replay shows which rendered node
VoiceOver announced as “image,” or which event a given pointer location
would trigger. The browser probe matches the hit-tested DOM node to its
native button ancestor and Chrome accessibility-tree node and records
the actual queued callback after one synthetic removal.

These traces leave both generated correction decisions unchanged.
Block Reset also needs a proven later-page functional correction.
Upload Remove still needs precise accessibility-name ownership evidence.
No generated or manual patch was applied.

## Pre-release sprint retrospective

This bounded pre-release sprint sits outside the formal post-publication
Agile cadence. Its 45-minute budget covered evidence intake, source
investigation, candidate assessment and validation. Existing diagnostic
evidence and the frozen checkout made the initial investigation faster
than estimated. The sprint continued through the contained browser
attempt, expanded source replays, probe preparation and validation.
The remaining browser evidence requires a runner that can apply the
existing containment profile. Estimates for browser-driven work should
account for runner availability separately from engineering effort.

Validation passed 478 tests with warnings treated as errors, both
original frozen benchmarks, and the functional naming benchmark. The
fresh disposable runtime preflight reproduced the expected revision,
source fingerprint, and installed optional tool versions. Preflight
did not execute browsers or verify containment. Preserved diagnostic
checksums passed.

For the next sprint, prioritize a contained automated overlap reproduction
and a minimal multi-page Block Reset fixture. Use both to establish
rendered identity and actual behavior before attempting any patch. Trace
Upload Remove's spoken target in the same rendered state if capacity
allows. Keep the estimated two-to-four-day nested-renderer work and the
accessible local AI environment in the [backlog](backlog.md). Release
readiness remains governed by the [release checkpoint](v0.2-release-checkpoint.md).
