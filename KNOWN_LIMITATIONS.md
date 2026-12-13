# CBPUT limitations and validation gaps

## Verified scope of the development checkout

- The CLI supports scanning and [reviewable correction patches](docs/review-patches.md) for eligible source patterns. Patch export requires explicit approval of the exact recommendation. Applying a patch requires its exact approved hash and a new disposable source copy, where the CLI verifies the edit and rescans. Browser behavior and accessibility still need independent validation.
- Detection covers supported Gradio source patterns and a limited set of embedded JavaScript naming patterns. Static analysis can miss behavior mediated by dynamic imports, dynamic attributes, unsupported factories, and external resources. The source bytes and syntax trees cannot establish the runtime accessible name, role, state, or behavior.
- Correction eligibility currently requires a direct Gradio constructor, an eligible literal label, an approved replacement, and reproducible findings. It checks the control’s own visibility and selected local references. This leaves gaps in evaluating hidden ancestors, external CSS and JavaScript, and styling or behavior dependent on dynamically generated interface elements.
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
  paraphrases and unknown states remain indeterminate. The frozen
  ebook2audiobook controls require review and receive no generated name.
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

- Runtime validation is not integrated. Verify rendered names, roles, relationships, state changes, keyboard and focus behavior, and screen reader usability with independent techniques. Source findings and benchmarks do not establish accessibility conformance.
- Review Windows path normalization for the current snapshot and correction workflow on a Windows runner. The implementation rejects drive-qualified and backslash-containing source paths, among other path checks. The successful v0.1 matrix does not verify the later correction workflow, and this inspection found no confirmed Windows defect.
- Some remaining ebook2audiobook controls may be event proxies for separately rendered modals. Investigate which controls receive focus and are announced before proposing corrections. The callback benchmark corroborates source-level event evidence.
- Investigate hidden ancestors, dynamic generation, and external styling or script effects on representative applications before widening eligibility. Their impact on any specific correction remains to be established.

See [development status](DEVELOPMENT_STATUS.md) for tested checks and [roadmap](ROADMAP.md) for release acceptance.
