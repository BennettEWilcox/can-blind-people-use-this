# Frozen Block Reset data integrity

Reference revision `86fb20825155265411f8314bc85cdf2cf0ad9f10`.
The functional issue below is separate from the circular-arrow name
reported in the [accessibility triage](frozen-accessibility-triage.md).

## Identity trace

1. `lib/core.py:5771–5789` creates original block records with UUIDs.
   The current list is initially copied from the original list.
   `align_blocks` can retain UUIDs across source reparsing where the
   correspondence is established.
2. `lib/gradio.py:710–760` creates reusable page slots. The reset
   registration captures a local slot number and receives session state
   only. It does not receive the page or the rendered block ID.
3. `_navigate` updates the page, then `_populate_page` sets each visible
   slot from `page * page_size + slot`. The visible label and text update.
   The previously registered Reset handler remains bound to the slot.
4. `_click_reset_block` reads original text at that local slot index.
   It returns the text to the current slot's textbox.
5. `_collect_page` writes the textbox value into the current list at
   the global page position. `_change_current_blocks` clears cached
   sentence data when text changes. `save_db_blocks` stores the current
   text and index using the existing UUID as the SQLite key.

## Confirmed persistence in isolated replay

The checks ran the exact frozen reset registration and selected frozen
render, navigation, preview-close, SQLite save and reload functions.
They used 31 distinct synthetic texts, synthetic stable IDs, and a
temporary SQLite database. They did not import or start the application.

- On the first page, Reset returned the respective original texts for
  slots 0 and 14.
- The first two visible slots on the second page represented Blocks 15
  and 16 but Reset returned originals 0 and 1. Navigating back restored
  the first-page mapping.
- The last page showed Block 30 in slot 0 with slot 1 hidden. Simulating
  preview close after Reset saved Block 0 text under Block 30's UUID.
  A fresh SQLite read returned the wrong text and an empty sentence
  cache for that UUID. The original Block 30 text and neighboring
  current records remained intact.

The affected data demonstrated here is the disposable **current edit
record** and its cached sentences. This replay establishes an enduring
wrong-record write in the isolated source path. Effects on synthesized
output remain unverified.

## Contained browser confirmation

Supervised Chromium 159.0.8154.59 used a synthetic 16-chapter EPUB.
Block 0 contained the lighthouse passage. Block 15 contained the
observatory passage before editing. Keyboard activation of Reset on
Block 15 replaced it with the full original Block 0 text. The original
and current records retained their correct text in the first browser
run's database because the probe did not exercise the editor save path.
A supervised Chrome 158.0.8127.109 run repeated Reset and closed the
chapter preview using its Cancel control. A post-shutdown read of the
disposable database showed that Block 15 kept its original UUID but
contained Block 0's text. Blocks 0 and 14 retained their own text.
No audio synthesis or Override Confirm activation took place. The
browser run therefore confirms both the wrong displayed reset result
and the persisted wrong text after closing the preview.

## Correction and regression boundary

A future correction should bind each visible slot to its stable block
ID at render time, resolve that same ID in the original records, and
validate that the slot still represents it before applying the result.
Missing, duplicate or stale IDs should prevent an update. Verify that
queued actions during page navigation cannot target a reused slot.
A page offset can reproduce the correct lookup for unchanged ordering,
but it cannot establish stable identity across reorder, reparse or
stale events.

Test default and later pages, multiple slots, the partial last page,
back-navigation, stale context, save and reload, and unchanged original
and neighboring records. Rendered verification must also show that the
control's existing keyboard interaction and hover coverage remain
effective. A label-only change remains ineligible.

An isolated executable contract checked stable-ID lookup across reordered
originals, stale page or revision rejection, missing and duplicate IDs,
partial pages and intentionally empty source text. It does not establish
how Gradio will carry and validate a render-time ID before applying an
asynchronous callback result. Resolve that integration in a later scoped
correction.

## Current upstream and contribution status

A read-only check of upstream main at
`18ad1320181bb8d46f5a430212332d860f002397` on December 11, 2026
found the same identity mismatch. The callback captures the local slot
at lines 753–754, while page population uses the global offset at line
3669. The reset handler at line 3775 still indexes the original list by
the local slot. This is a source confirmation for upstream main. The
browser evidence applies to the frozen revision.

A correction was subsequently implemented in a separate contribution
checkout. It binds the reused slot to the rendered stable block ID and
rejects stale reset callbacks. The same focused regression failed before
the patch and passed after it. In contained Chromium, keyboard activation
restored Block 15, and closing the preview preserved its ID and correct
text in the database. Neighboring records remained intact. A separate
source-level check exercised the Confirm save path. Full synthesis and
cross-platform behavior remain unverified, and submission still requires
approval. The frozen benchmark remains unchanged.
