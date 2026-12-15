# CBPUT development instructions

## Scope and ownership

These instructions apply throughout the repository. CBPUT is a source-aware accessibility project. See the README for the current license and historical permissions. The project owner sets product direction and requirements, approves architecture, evaluates accessibility, and authorizes releases. Codex implements approved objectives, investigates code, writes and runs tests, and prepares changes for review. Record approved decisions and enough development context for a new session to resume independently.

Read [Development status](DEVELOPMENT_STATUS.md) before resuming work. Use [Roadmap](ROADMAP.md) for product direction and release criteria, [Design decisions](DESIGN_DECISIONS.md) for architecture, [Known limitations](KNOWN_LIMITATIONS.md) for verification gaps, and [Contributing](CONTRIBUTING.md) for contribution procedures.

## Authorization and preservation

Implement and test explicitly approved development objectives. Inspect the working tree before editing and preserve unfinished work. Obtain explicit owner authorization before creating a Git commit, pushing, publishing a release, submitting an upstream issue or pull request, making a significant architectural change, changing license terms, adding a substantial dependency, or overwriting or discarding unfinished work. Authorization applies to the operation granted. An explicitly approved local commit batch authorizes each local commit within the stated scope without separate per-commit approval. Keep milestones in distinct commits. For each one, review the staged diff, run the full strict suite and both frozen ebook2audiobook benchmarks, and update persistent development documentation. Stop for unresolved validation failures, significant architectural decisions, new dependencies, licensing concerns, or work outside the approved scope. Batch authorization applies only to local commits. External correspondence requires separate explicit authorization, as do pushes, releases, and upstream contributions. Prepare proposed changes, validation results, and a suggested commit message for review. Keep unfinished development and private project information out of public submissions.

## Engineering and validation

Keep source analysis deterministic, conservative, explainable, and usable locally without mandatory external AI services. Maintain clear module responsibilities and avoid premature generalization. Apply the functional intelligibility policy in the roadmap. Identifiers supply suggestive evidence. Preserve competing interpretations and distinguish detection, functional-intent, and correction confidence. Prefer the smallest effective correction and preserve visual presentation, behavior, and unrelated accessibility.

Add appropriate positive, negative, and edge-case regression tests for every substantive feature. Before presenting implementation changes for approval, run the complete strict suite from the repository root using the existing virtual environment:

    PYTHONDONTWRITEBYTECODE=1 PYTHONWARNINGS=error .venv/bin/python -B -W error -m unittest discover -s tests

Run the relevant frozen and independent application benchmarks when behavior could affect them. Investigate changes in findings, warnings, or behavior. Keep assertions, warning settings, and benchmark expectations intact when investigating failures. Record the tested revision, environment, scope, results, and limitations. Describe source analysis, rendered validation, and manual screen reader observations at their respective evidence levels.

## Assignment execution

Follow the [development operating model](docs/development-operating-model.md),
including assignment identity, resource budgets, intervention checkpoints,
adaptive reasoning effort, event-driven monitoring, authoritative handoffs,
outcome-based performance measurement, and independent telemetry validation.
These requirements supplement existing technical acceptance and authorization
rules without relaxing them.

## Accessible reports

Use screen-reader-friendly plain text and descriptive headings, including for reports read through pointer tracking. Summarize changed files, behavior, test results, limitations, and decisions in prose. Explain the practical significance of failures and the next action. Keep essential information available in text without depending on icons, color, graphical progress, or visual diffs. Perform authorized Terminal operations directly when possible.
