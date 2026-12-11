# Agile development operating model

This operating model takes effect immediately after v0.2.0 is published.
The first formal sprint begins on the first development day after publication.
Current v0.2.0 work continues under the existing plan and release gates.

## Daily sprint planning

Use one capacity-based, release-oriented sprint per development day. At the
start of the day, the owner and Codex establish available owner and engineering
capacity separately. Include the owner's review, approval and supervised
testing availability. Reserve time for validation and documentation as part
of engineering capacity.

For each proposed objective, record:

- Priority and intended outcome.
- Estimated effort and the capacity needed from the owner and engineering.
- Target release and acceptance criteria, including required validation.
- Dependencies, blockers, and any owner decision required.
- Whether the objective is planned work or an optional stretch objective.

The owner approves the scope and priority. When capacity is limited, select
a smaller, verifiable outcome. Stretch objectives are optional and fit only
within approved scope and remaining capacity. Update the plan when capacity,
dependencies, or evidence change. The owner approves material changes to
sprint scope, roadmap sequencing, or incremental release scope.

## Living records

| Record | Location and purpose |
| --- | --- |
| Roadmap | [ROADMAP.md](../ROADMAP.md) holds milestones, sequencing, and release gates. Update it when approved decisions change the direction. |
| Prioritized backlog | Maintain the [prioritized backlog](backlog.md) and use it as input to formal sprint planning. Record priorities, target releases, dependencies, and links to existing requirements and evidence. |
| Current sprint plan | Keep one dated plan in `docs/sprints/`, with a current-plan link in [DEVELOPMENT_STATUS.md](../DEVELOPMENT_STATUS.md) after the first sprint begins. |
| Release changelog | Use the existing `docs/releases/` release notes as the versioned changelog. Record validated changes and limitations for the target release and distinguish drafts from published releases. |
| Historical sprint records | Close each dated plan with its results and retain it in `docs/sprints/`. Link related commits, validation and unfinished work rather than duplicating them across files. |

Keep public-facing records free of private strategy, sensitive diagnostics,
and unnecessary personal information. Store any required private details
separately and refer to them only within approved boundaries.

## Sprint completion

Record the delivered capabilities, exact commit hashes, validation results,
unfinished objectives, and blockers. Compare estimated and actual effort
and note causes of significant variance, including unavailable owner
review or test capacity. Record brief retrospective observations and any
specific improvement for the next sprint. Return unfinished objectives to
the backlog with their current evidence and next decision or action. Keep
release changelog entries tied to the target version. A sprint can close
with unfinished work or without publishing a release.

## Execution and approval

Codex may autonomously execute approved sprint objectives within
[existing engineering and authorization rules](../AGENTS.md). Preserve
strict regression and benchmark validation, independent evidence,
correction eligibility, Core/Spatial licensing boundaries, and relevant
release acceptance criteria. Sprint approval does not grant additional
permissions for commits, remote operations, external contributions, or
publication. Release publication always requires explicit owner approval.
