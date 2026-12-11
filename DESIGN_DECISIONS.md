# CBPUT design decisions

## Implemented architecture

### Local, framework-aware static analysis

The scanner discovers Python source and parses it without executing the target application. Scope, project-local imports, and supported component patterns establish the context for Gradio rules. Tree-sitter analyzes supported JavaScript naming patterns in that context. The pipeline uses deterministic source evidence and can run locally with the packaged dependencies. This supports repeatable findings and local analysis of proprietary source.

### Detection and correction have distinct thresholds

Detection can cover constructs for which replacement would be unsafe or uncertain. The current correction generator requires an explicitly approved name and a narrowly eligible high-confidence, unresolved Gradio finding. It checks source bytes and locations before previewing a change. Project-level correction captures bounded source bytes, reproduces findings, and differentially rescans the proposed edit in memory. This guards against stale evidence and changes to unrelated findings within the supported source-analysis scope.

### Context and evidence retain provenance

Remediation context records control and callback source details, including event bindings, argument expressions, and defaults. The functional-intent modules add immutable evidence records and a vocabulary for strength, actions, targets, uncertainty, and conflicts. Identifier collectors produce suggestive evidence. The callback body trace keeps established source observations distinct from conditional paths and unresolved calls. See [development status](DEVELOPMENT_STATUS.md) for their integration and testing status.

### Source-backed callback and naming assessment

The internal Gradio analyzer tracks event argument provenance and the
effects of a bounded set of source constructs. A concrete visibility
update or Textbox clear can support a proposed name when its target has an
explicit label and the control context is sufficiently clear. The output
separates detection, interpretation, and recommendation confidence. It
leaves ambiguous effects to review, abstains where evidence is missing,
and evaluates readable names only against supported actions and targets. Indeterminate names are preserved, and misleading names go to review.
The recommendation API has no connection to the scanner or correction
application pipeline.

## Established product policy

A naming recommendation should follow evidence about a control’s function, associated objects, interface context, and state. Several suggestive identifiers do not establish high confidence. Detection confidence, functional-intent confidence, and correction confidence answer different questions. Preserve names that communicate purpose adequately and favor the smallest effective correction. Human review authorizes consequential changes and resolves uncertain cases. CBPUT should independently investigate and recommend a correction when the evidence supports one.

## Proposed capabilities

Use detection, functional investigation, remediation decisions, correction
generation, independent validation, and delivery to guide future module
boundaries. Retain the existing module structure for now. In v0.2, demonstrate
the workflow in Gradio before adding framework adapters. Future adapters
should reuse shared evidence, remediation, and validation structures.

Keep the correction recommender from serving as the sole verifier. Retain
separate evidence for source observations, inferred intent, proposed
semantics, rendered properties, observed behavior, and screen reader
experience. Prioritize optional Playwright and axe-core evaluation for
browser validation. See the [competitive assessment](COMPETITIVE_ANALYSIS.md)
for the proposed workflow and evaluation plan.

- Extend callback investigation and source-backed recommendations to more state transitions. Expand from missing names to inaccurate, misleading, insufficiently intelligible, and stale state-dependent names. Send and stop, play and pause, mute and unmute, expand and collapse, start and cancel, and connect and disconnect are examples.
- Extend reviewable proposals to Git patch generation and approved on-disk application. Architectural review should address filesystem consistency, external styling and scripts, visual preservation, and behavioral safety.
- Independently validate rendered names, roles, states, and relationships, keyboard and focus behavior, dynamic state, and functional regressions. Investigate optional, vendor-neutral integrations with Playwright, axe-core, and assistive technology. Include manual screen reader evaluation and plan appropriate assessment of CBPUT’s future GUI.

See [development status](DEVELOPMENT_STATUS.md) for the provisional sequence, the [roadmap](ROADMAP.md) for product direction, and [known limitations](KNOWN_LIMITATIONS.md) for verification gaps.

### Dialog forwarding review evidence

A literal or templated click-forwarding relationship can identify markup for review.
The analyzer records when a forwarding div or span has no native button semantics
or explicit keyboard focus. It also reports multiple source matches and repeated
literal element IDs. These observations do not establish which elements coexist at
runtime, which element owns the accessible name, or whether a correction is safe.

For a verified visible action and internal click proxy, a native button with an
action-specific name and an inert proxy is a candidate design. A synthetic
Gradio 6.32.0 fixture verified one queued backend event per Enter or Space
activation, proxy exclusion from Chromium's accessibility tree and focus return.
Verify visual parity, corrected application behavior, and screen reader
experience independently before treating an application correction as eligible.
