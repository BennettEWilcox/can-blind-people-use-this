# Product workflow requirements

These requirements describe the planned product workflow. Existing v0.2.0
release acceptance criteria and Core/Spatial boundaries continue to apply.

## Resumable pipeline

Present these operations in this order:

1. Project assessment.
2. Find labels.
3. Correct labels.
4. Find hitboxes.
5. Correct hitboxes.
6. Comprehensive validation and reporting.

Make operations independently selectable. Show prerequisites when an
operation depends on another operation or saved evidence. Store persistent
checkpoints with source identity, evidence and configuration. Resume a
matching checkpoint and reanalyze the affected scope when inputs change.
Invalidate dependent results and preserve still-valid unrelated results.
Core owns label analysis and correction. Spatial owns specialized hitbox
analysis, correction and spatial validation.

## Progress and interruption

Keep the operation status list stable. Use a single pie-fill progress
indicator for the active operation. Expose the active operation, status,
and progress as text or accessible values so the fill is supplemental.
When progress cannot be measured, communicate the current activity without
inventing a percentage.

Pause offers **Resume**, **Save and stop**, and **Stop without saving**.
Resume continues the paused run. Save and stop persists the latest
consistent checkpoint before stopping. Stop without saving discards
unsaved run state and preserves earlier saved checkpoints and project
files.

At correction-stage checkpoints, offer **Continue** or **Review and push
updates**. Review opens the cumulative correction log and review workflow.
It does not itself apply corrections or authorize remote publication.

## Correction review and authorization

Keep a cumulative correction log with a checkbox for each eligible item,
**Select all**, **Deselect all**, and **Restore recommendations**. The
select-all controls operate only on selectable items. Restore
recommendations reinstates the default selection for the current evidence.

- Validated recommendations are checked by default.
- Ambiguous suggestions that are technically eligible are unchecked by
  default and display the reason for uncertainty.
- Technically ineligible corrections are disabled and explain the blocker.

Require explicit confirmation of the selected edits before applying them.
Any source or evidence change that invalidates an approved edit requires
fresh review. Remote publication requires separate explicit authorization
for the exact operation and destination.

## Screenshots and spatial evidence

Provide clickable screenshots that highlight the control and its current
and proposed hitbox boundaries. Supply equivalent keyboard-accessible
navigation and text descriptions of findings and boundaries. Identify the
screenshot state, source or runtime identity, viewport and zoom so findings
can be reproduced.

Evaluate existing tooling and its licensing before implementing a custom
viewer. Playwright screenshots and locator geometry can provide capture and
bounds, and its Apache-2.0 Trace Viewer can already highlight action targets
and click positions. axe-core's MPL-2.0 result targets can help locate
accessibility findings. Neither result independently provides a validated
proposed hitbox or confirms screen reader recognition. Evaluate reuse for
local presentation, evidence privacy, licensing, and redistribution before
adopting a viewer or format.
[Playwright Trace Viewer](https://playwright.dev/docs/trace-viewer)
[Playwright locator geometry](https://playwright.dev/docs/api/class-locator#locator-bounding-box)
[Playwright license](https://github.com/microsoft/playwright/blob/main/LICENSE)
[axe-core API](https://github.com/dequelabs/axe-core/blob/develop/doc/API.md)
[axe-core license](https://github.com/dequelabs/axe-core/blob/develop/LICENSE)

Defer visual screen reader recognition mapping until after v1.0. When a
release requires manual screen reader verification, record it separately
from browser hit testing and pointer activation. Manual VoiceOver and
automated screen reader validation are deferred for v0.2.0.
