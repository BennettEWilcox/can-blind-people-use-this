# Agile development operating model

Capacity-based sprint planning applies immediately, including
development preceding v0.2.0 publication. Existing technical acceptance,
authorization, licensing, and publication requirements remain in effect.

## Capacity-based sprint planning

Plan bounded, release-oriented sprints according to available engineering
capacity, provider usage limits, owner availability, dependencies, and
release priorities. Multiple sprints may occur during a development day.

Establish available owner and engineering capacity separately. Include the owner's review, approval and supervised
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

## Sprint execution modes

- Parallel (P): concurrent owner-operated procedures and delegated
  engineering, with defined time and capacity boundaries.
- Manual (M): owner-operated procedures and planning assistance,
  without consumption of the designated engineering provider quota.
- Autonomous (A): delegated engineering within approved scope,
  capacity limits and a defined stopping condition.
- Hybrid (H): deliberate sequencing of multiple execution modes.

Owner availability is a separate capacity constraint.
Autonomous execution does not remove independent acceptance
or owner authorization requirements.

Time limits and resource limits are established for each sprint.
Provider exhaustion or a planned capacity cutoff stops the
affected resource, not necessarily all productive work.
Manual activities may continue when suitable.

Use a default engineering capacity reserve of ten percent
of the applicable short-window allowance unless the owner
explicitly approves an exception. Record any exception.

## Engineering resource allocation

Use specialized AI engineering resources for complex implementation,
architectural investigation, and independent technical acceptance.

Prefer deterministic owner-operated procedures for suitable regression
execution, documentation, evidence preservation, practical accessibility
testing, and distribution preparation.

Alternative AI engineering resources require qualification before their
outputs can be accepted. Candidate implementation and independent
acceptance remain separate responsibilities.

Record elapsed time, available token usage, provider quota consumption,
validation results, rework, and delivered outcomes. Distinguish measured
resource savings from estimates.

Provider interruptions require documented checkpoints and do not
authorize relaxation of technical safeguards.

## Engineering performance measurement

Record accepted objectives separately from attempted work.
Where practical, measure:

- Accepted objectives per elapsed hour.
- Accepted objectives per active owner hour.
- Accepted objectives per unit of engineering quota.
- First-pass acceptance and rework.
- Owner interventions and unattended completion.
- Preparation, execution, review and integration overhead.

Define objective scope and complexity before comparing results.
Distinguish product engineering, process development and
experimental qualification.

Record unavailable measurements as unknown rather than zero.
Do not infer productivity improvements solely from concurrent
execution, elapsed-time compression or reduced quota usage.

Maintain persistent handoffs containing exact revisions,
completed objectives, validation evidence, remaining work,
blockers and authorization boundaries.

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
