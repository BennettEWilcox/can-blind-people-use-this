# Native HTML naming analysis

## Scope

CBPUT analyzes bounded static source evidence for naming
of native HTML controls.

This capability does not compute browser accessible
names, certify WCAG compliance or replace rendered
accessibility-tree and manual screen reader testing.

## Available rules

- `CBPUT-HTML001`: Native HTML button naming.
- `CBPUT-HTML002`: Native HTML hyperlink naming.
- `CBPUT-HTML003`: Supported native HTML form-control naming.

Supported form controls include select and textarea
elements and input types text, email, password, search,
tel, checkbox, radio, submit, reset, button and image.

Hidden inputs and supported statically hidden controls
are excluded. Anchors without href are not treated
as native hyperlinks.

Custom widgets, unsupported input types and complex
interactive structures remain outside the bounded
native-control scope.

## Naming evidence

Supported mechanisms include:

- Explicit aria-label attributes.
- Bounded document-local aria-labelledby references.
- Native explicit and implicit label associations.
- Supported text and image-alternative content.
- Appropriate native input values and default mechanisms.
- Supported title fallback evidence.

Descriptions alone are not treated as names.

Text extraction preserves source whitespace around
entities and decodes supported character references
once.

HTML void-element source intervals are normalized to
their opening tags, preventing valid following label
text from being absorbed into a void element.

## Evidence classification

Present means that a supported naming mechanism supplies
source evidence. It is not proof of an appropriate
computed accessible name or meaningful control purpose.

Absent means that no supported naming evidence was
detected within the bounded analysis. An unresolved
source-analysis finding is generated.

Indeterminate means that ambiguity or unsupported
semantics prevent a supported conclusion. A distinct
review observation is generated instead of a finding.

Examples requiring further review include:

- Duplicate or unresolved naming references.
- Chained or self-referential naming.
- Ambiguous duplicate attributes.
- Template expressions.
- Unsupported descendant semantics.
- Relevant class or style dependencies.
- Uncertain native fallback behavior.
- Traversal and source reconstruction limits.

## Reporting

Run:

    cbput scan ./project --format json

To reject incomplete file coverage and indeterminate
naming evidence:

    cbput scan ./project --strict-coverage

Review observations remain visible when confidence or
remediation-status filters exclude findings.

Default mode can return zero for a review-only report.
Inspect observations or use strict coverage rather than
interpreting a successful exit as accessibility approval.

Source coordinates are one-based UTF-8 byte positions.

## Remaining limitations

The current implementation does not establish:

- General equivalence between the parser and browser DOM.
- Full accessible-name computation.
- Rendered CSS or JavaScript state.
- Comprehensive native or custom widget accessibility.
- Accessible-name functional adequacy in every context.
- Cross-browser or native screen reader behavior.
- General web accessibility compliance.
- Automatic HTML correction eligibility.
- Formal SARIF schema qualification.

## Qualification checkpoint

S11-A6 qualification was completed locally on December
15, 2026, in the isolated v0.3.1 web-foundation
development checkout.

The combined regression suite passed 649 Python tests,
including all 47 HTML integration specifications and
five additional void-element recovery tests.

Nine spatial JavaScript tests passed. Both frozen
application benchmarks exactly matched their accepted
baselines.

Sixteen independent integration checks and eighteen
independent architecture and web coverage checks passed.

The tree-sitter-html 0.23.2 dependency was qualified
locally with tree-sitter 0.27.0 and
tree-sitter-javascript 0.25.0.

Publication and final cross-platform distribution
qualification remain separate authorization gates.
