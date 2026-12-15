# CBPUT limitations and validation gaps

## Verified scope of the development checkout

- The CLI supports scanning and [reviewable correction patches](docs/review-patches.md) for eligible source patterns. Patch export requires explicit approval of the exact recommendation. Applying a patch requires its exact approved hash and a new disposable source copy, where the CLI verifies the edit and rescans. Browser behavior and accessibility still need independent validation.
- Detection covers supported Gradio source patterns and a limited set of embedded JavaScript naming patterns. Static analysis can miss behavior mediated by dynamic imports, dynamic attributes, unsupported factories, and external resources. The source bytes and syntax trees cannot establish the runtime accessible name, role, state, or behavior.
- Correction eligibility depends on the supported correction path. Direct literal edits require conservative constructor and label evidence. Additional bounded review paths support selected dialog templates and repeated Gradio controls using proven constructor provenance and existing naming-map ownership. Exact approval, reproducible evidence and applicable independent validation remain required. The available visibility and reference checks depend on the correction path. This leaves gaps in evaluating hidden ancestors, external CSS and JavaScript, and styling or behavior dependent on dynamically generated interface elements.
- Project source snapshots read files individually. Fingerprints and recapture checks detect some inconsistencies, but do not provide an atomic filesystem transaction.
- The functional-intent collector uses a fixed English action vocabulary and ASCII identifier patterns. Unrecognized words can appear as target hints, and non-ASCII identifiers are skipped. Callback parsing covers simple references and lambda calls, and event associations cover direct names. The evidence cannot establish target identity, object mutation, or behavior from identifier text.
- The conflict heuristic flags a small set of opposing actions when their inferred target wording matches. A match can reflect conditional behavior or a state transition. Missing or divergent target wording can leave real conflicts unresolved. The identifier collector supplies no names or corrections. See [development status](DEVELOPMENT_STATUS.md) for validation and integration scope.

- Callback analysis records bounded source observations inside some otherwise
  unsupported paths, including local helper returns and guarded state writes.
  Dynamic dispatch, exception ordering, loops, and actual state values
  remain unresolved. An unverified Gradio input binding can support a
  conditional trace only. Source click forwarding and HTML output
  relationships do not establish the browser control or its accessible
  properties.
- Name suggestions cover simple visibility changes and Textbox clears.
  Adequacy assessment recognizes a narrow vocabulary and requires explicit
  action, target and, where applicable, state evidence. Unsupported
  paraphrases and unknown states remain indeterminate. The original frozen
  ebook2audiobook benchmark retains its review-only expectations.
  A separate pinned application revision supports an independently
  qualified generated Reset naming-map correction.
- The [functional naming benchmark](docs/functional-naming-benchmark.md)
  is a source and supplied-evidence baseline. Independent browser and
  screen reader observations, behavior verification, and equivalent
  competitor runs remain outstanding.

## Verification outstanding

- Commercial and emerging competitor workflows have yet to be benchmarked
  against equivalent fixtures. The [competitive assessment](COMPETITIVE_ANALYSIS.md)
  records documentation and author-reported results. Functional-intent
  accuracy, abstention, behavior preservation, and effort savings remain
  unmeasured comparatively.
- Playwright and axe-core are candidate runtime integrations. Assess exact
  package versions, transitive licenses, and redistribution obligations before
  adoption. Automated scans can confirm the results of their own checks.
  Functional naming and screen reader experience require separate evidence.

- Independent browser validation is available through optional tooling
  and supervised procedures. A generated Reset naming-map correction
  has passed contained browser qualification on a pinned application
  revision. These results do not establish comprehensive runtime
  coverage, automatic end-to-end remediation, screen reader usability
  or accessibility conformance.
- Fresh upstream ebook2audiobook source at
  dcf8af18ab59c2f688f89a58822f75a577cabebe uses a changed nested naming
  structure. Current ownership proofs do not establish an eligible
  path for the Reset correction. CBPUT withheld the edit. The earlier pinned qualification
  remains valid only within its recorded evidence scope.
- The December 13 portability checkpoint passed all nine hosted
  Linux, macOS and Windows configurations across Python 3.12, 3.13
  and 3.14. The local strict suite contains 518 tests. UTF-8 fixture
  decoding and CRLF source handling were corrected without changing
  canonical license bytes or weakening source fingerprints.
- Coordinated transaction staging requires safe descriptor-relative
  filesystem primitives. Unsupported platforms refuse preparation
  and application. Platform-specific skips remain intentional.
  Hosted CI success does not establish full transaction support on
  Windows.
- Some remaining ebook2audiobook controls may be event proxies for separately rendered modals. Investigate which controls receive focus and are announced before proposing corrections. The callback benchmark corroborates source-level event evidence.
- Investigate hidden ancestors, dynamic generation, and external styling or script effects on representative applications before widening eligibility. Their impact on any specific correction remains to be established.

## Deferred milestone capabilities

- The qualified Spatial correction covers static horizontal spacing
  between undersized adjacent targets in a component-level Chromium
  fixture. A reviewer must establish source ownership, effective target
  geometry, supported utility values and state coverage. Fingerprints
  verify artifact identity. They do not interpret the artifact contents
  or authenticate the reviewer's conclusions. The planner is an internal
  interface for reviewed evidence. Full Tauri, WebKit and native screen
  reader behavior remain unverified for this correction.
- Expanded nested naming-map ownership and state-dependent writer
  analysis remain development objectives.
- Comprehensive manual and automated screen reader validation remains
  deferred beyond v0.2.0.
- Cross-application correction qualification remains a separate
  contribution objective.

See [development status](DEVELOPMENT_STATUS.md) for tested checks and [roadmap](ROADMAP.md) for release acceptance.
