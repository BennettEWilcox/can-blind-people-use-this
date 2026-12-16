# CBPUT development roadmap

This roadmap describes intended development directions, not commitments to specific release dates.

The [Agile development operating model](docs/development-operating-model.md)
applies immediately, including pre-release development.

## Pre-1.0 versioning

Use `0.N.P` for published package versions and `v0.N.P` for release tags.
`0.N` identifies a roadmap milestone. Start it at `0.N.0` and increment
`P` for subsequent validated capability or maintenance releases within that
milestone. For example, `0.3.1` may add a documented capability within
the v0.3.x scope. Release notes identify capability changes, fixes, and any
compatibility impact. Use Python prerelease notation such as `0.2.0rc1`
for release candidates. Release-specific acceptance gates still apply.
Version metadata is changed during release preparation.

## Version 0.1: Core command-line analyzer (published)

- Framework-aware Gradio analysis.
- Python source and import resolution.
- JavaScript naming evidence detection.
- Text, JSON and Markdown reports.
- Regression and real-application benchmarks.
- Installable Python distributions and cross-platform CI.

## Version 0.2: Contextual remediation and independent validation

1. Establish development baseline. (Complete)
2. Investigate remaining real-world findings. (Source investigation complete for the frozen and audited revisions; supervised frozen triage complete for the documented cases)
3. Establish structured remediation architecture. (Complete for supported source patterns)
4. Generate contextual source corrections. (Source-backed naming and exact-name approval implemented; app corrections still require sufficient evidence)
5. Generate reviewable Git patches. (Implemented and demonstrated)
6. Safely apply explicitly approved corrections. (Implemented for new disposable source copies; demonstrated in an isolated checkout)
7. Verify corrected source through rescanning. (Implemented and demonstrated with disposable source)
8. Implement differential analysis. (Implemented for the supported static correction workflow)
9. Implement SARIF and GitHub integration. (Local SARIF export implemented; authorized hosted ingestion pending)
10. Establish independent runtime accessibility validation. (Generated naming-map correction independently qualified on pinned real application; comprehensive screen reader verification deferred)
11. Conduct a second ebook2audiobook audit and upstream contribution. (Fresh source audit and eligibility investigation complete; unsupported changed naming ownership safely withheld; contribution qualification remains separate)
12. Complete release validation, documentation and publication. (Technical milestone achieved; 518 strict local tests and nine hosted platform configurations passed at the December 13 portability checkpoint; final distribution qualification and publication pending)

### Evidence-based and state-dependent naming

Develop the ability to investigate a control's function, associated objects,
callback behavior, interface context, and state, and recommend an accessible
name when the evidence supports one. Use human approval to authorize changes
and require review where evidence is insufficient or conflicting.

Expand progressively from missing names to names that mislead, fail to
communicate purpose, or remain stale when the action changes. Representative
state transitions include send and stop, play and pause, mute and unmute,
expand and collapse, start and cancel, and connect and disconnect. These are
development objectives. See the [design decisions](DESIGN_DECISIONS.md) for
current implementation boundaries and [regression planning](DEVELOPMENT_STATUS.md#regression-planning-from-user-observations) for reported symptoms.

### v0.2 engineering priorities

- Keep Gradio as the primary framework and prioritize functional interpretation
  before expanding detection coverage.
- Establish versioned competitive fixtures and a third-party dependency and
  license register during v0.2.
- Prioritize optional Playwright and axe-core evaluation for independent
  runtime validation.

### Competitive capability reviews

Complete the first [competitive capability review](COMPETITIVE_ANALYSIS.md)
before beginning callback behavior analysis. Evaluate source investigation,
naming recommendations, correction generation and safety, runtime validation,
dynamic state, and local operation. Verify actual capabilities and use the findings to inform architecture
and roadmap priorities. Revisit the assessment before v0.3 framework expansion
and before v0.9 commercial readiness.

### Deferred beyond 0.2.0

Expanded JavaScript naming ownership, writer reachability and control-flow
analysis, and alias and mutation tracking remain deferred. Keep existing
JavaScript discovery and browser-assisted verification. Abstain from correction
when the available evidence cannot establish ownership or any other condition
for eligibility.

## Version 0.3.0: Generalized spatial correction

The required technical milestone is demonstrated correction of a
real third-party application spatial accessibility defect.

Acceptance requires:

- Independent detection and reproducible runtime evidence.
- Source correlation with the affected interactive control.
- A generated correction using generalized mechanisms rather than
  application-specific exceptions.
- Independent before-and-after spatial and functional verification.
- Preservation of intended appearance, accessible semantics,
  keyboard behavior and unrelated functionality.
- Fingerprinted evidence, explicit approval, safe abstention and
  verified rollback behavior.

Detection alone, synthetic fixtures alone, or a manually authored
application patch do not establish this milestone.

The bounded static spacing correction has passed a real third-party
component qualification in Chromium. The generated edit resolved the measured
spacing deficiency and preserved the tested interactions. Integration and
release qualification remain separate. See the
[spatial evidence contract](docs/spatial-evidence.md) for the supported scope.

## Version 0.3.1: Web Foundation

The Sprint 11 implementation milestone has been accepted.

- Structured analysis coverage and strict coverage mode.
- Generalized internal analyzer dispatch.
- Bounded native HTML and ARIA naming evidence.
- Separate reporting of indeterminate observations.
- Reproducible general web benchmark with 40 applicable
  scenarios and 40 deferred scenarios.

Release qualification and publication remain separate gates.

## Subsequent v0.3.x: General web accessibility expansion

- Planned dedicated support includes HTML, CSS, ARIA, JavaScript, TypeScript, React,
  Next.js, and Angular. Preserve existing capabilities and defer dedicated
  adapters for other frameworks.
- Continue generalized browser assessment of rendered pages regardless
  of their originating framework. Document limitations in source
  correlation and correction coverage for deferred frameworks.
- Assess accessible names, forms, tables and action controls.
- Correlate browser findings with supported source patterns.

See the [research checkpoint](docs/roadmap-research-checkpoint.md#technology-adoption-evidence)
for adoption figures, question denominators, and limitations.

## Version 0.4: Accessibility conformance assessment

- Integrate the W3C WCAG-EM evaluation methodology.
- Investigate interoperability with the official WCAG-EM Report Tool.
- Map findings and independent evidence to WCAG criteria.
- Record manual assessments, evaluation scope and limitations.
- Produce accessible reports and comparative assessments.
- Distinguish passed, failed, untested and inapplicable requirements.

## Version 0.5: Accessible GUI and standalone executables

- Explore a local graphical interface sharing the command-line engine.
- Support independent screen reader operation and keyboard navigation.
- Provide accessible reports, progress and error announcements.
- Investigate standalone cross-platform distributions.
- Publish a scoped WCAG-EM-based accessibility self-assessment before GUI release.

## Version 0.6: Contribution workbench

- Repository discovery and repeatable analysis.
- Finding investigation and before-and-after comparison.
- Contribution preparation and pull-request tracking.
- Integrated remediation and verification workflows.

## Version 0.7.x: Assistive technology interoperability

- Limit primary screen reader integrations to VoiceOver, NVDA, and JAWS.
- Treat Freedom Scientific Fusion as supplemental JAWS compatibility testing.
  Evaluate JAWS Inspect as an optional evidence tool.
- Hands-on screen reader testing is currently available on macOS with
  VoiceOver only. Vendor documentation informs planning for Windows.
- An earlier, optional VoiceOver automation pilot may be evaluated separately
  after its permissions and setup are approved. Continue manual verification
  of screen reader experience.

See the [research checkpoint](docs/roadmap-research-checkpoint.md#assistive-technology-automation)
for tool and environment prerequisites.

Additional objectives include:
- Support vendor-neutral accessibility evidence formats.
- Analyze dynamic accessible names and interface states.
- Investigate native desktop accessibility assessment using macOS
  Accessibility APIs, Windows UI Automation, and Linux AT-SPI.

### Long-term operating modes

These modes are future research and development objectives.

- Source analysis investigates and corrects defects in available source code.
- Runtime analysis assesses running applications regardless of source availability.
- Combined analysis correlates runtime accessibility defects with their
  underlying source implementations.

For proprietary applications without available source code, investigate
generating reproducible accessibility defect reports and actionable
remediation recommendations. Source patches require access to the
implementation.

## Version 0.8: Enterprise development workflows

- IDE integration and developer-facing remediation tools.
- Expanded repository and continuous integration support.
- Enterprise audit trails and configurable policies.
- Local and offline analysis of proprietary source code.
- Extensible rule and integration interfaces.

## Version 0.9: Commercial readiness

- Independent external product validation.
- Security review and dependency auditing.
- Software bill of materials and license inventory.
- Document development provenance and intellectual property ownership.
- Measure remediation accuracy, developer acceptance and time savings.
- Evaluate interoperability and deployment requirements for enterprise and OEM use.

## Version 1.0: Mature accessibility platform

An integrated accessibility analysis, remediation, verification and conformance assessment environment supporting multiple frameworks, operating systems and development workflows.

## Post-v1.0: Industry-specific expansion

- Odoo, OWL, XML and QWeb templates.
- Frappe and ERPNext interfaces.
- Inventory, manufacturing and enterprise workflow accessibility.
- Candidate projects include Odoo, OCA modules, ERPNext and InvenTree.
- These projects have not yet been audited by CBPUT.

## Functional intelligibility policy

CBPUT prioritizes functional accessibility over linguistic or stylistic perfection.

- Accessible names should communicate the purpose of a control within its context.
- Preserve existing names that are sufficiently intuitive to screen reader users.
- Do not propose corrections solely for grammar, capitalization, abbreviations or stylistic preferences.
- Evaluate accessible names in relation to control roles, interface context and application state.
- Investigate missing, misleading, ambiguous or functionally inadequate names.
- Preserve visual presentation and application behavior wherever practical.
- Distinguish detection confidence from correction confidence.
- Require human review when control intent or correction safety cannot be established.
- Do not treat source-code naming evidence as proof of runtime accessibility.
- Prefer the smallest effective correction over unnecessary interface changes.

## Independent accessibility validation policy

CBPUT must distinguish source-code analysis, automated runtime testing and human-verified accessibility.

- Establish reproducible before-and-after runtime test procedures.
- Investigate Playwright and axe-core as independent validation tools.
- Inspect rendered accessible names, roles, states and relationships.
- Evaluate keyboard operation, focus management and dynamic interface changes.
- Conduct manual screen reader testing of affected functionality according to
  the applicable milestone. Record screen reader usability separately
  from automated browser accessibility evidence.
- Preserve application behavior and verify functional regressions.
- Record application revisions, test environments and validation results.
- Report unsupported, untested and inconclusive conditions explicitly.
- Keep external validation integrations optional and vendor-neutral.
- Do not represent automated testing as comprehensive accessibility certification.
- Apply these principles to CBPUT itself as its user-facing interfaces evolve.

## Version 0.2 release acceptance criteria

- Audit a fresh upstream revision of ebook2audiobook using the release candidate.
- Independently investigate remaining accessibility findings.
- Eliminate false positives and unnecessary naming changes.
- Demonstrate generated contextual source correction against a
  pinned real application revision with exact approval.
- Preserve the independently qualified correction case study.
- Investigate fresh upstream eligibility and abstain where changed
  source patterns exceed supported proof boundaries.
- Rescan applicable corrected source and independently validate browser
  accessibility-tree properties, keyboard navigation and activation,
  pointer interaction, focus, visual preservation, callback behavior,
  and functional regressions.
- Complete final regression, distribution, dependency and licensing
  qualification for the release candidate.
- Document a reproducible case study with results and limitations.
- Obtain explicit owner authorization before formal publication.
- Second-application correction qualification is not a v0.2.0
  release prerequisite.
- Generalized spatial correction is reserved for v0.3.0.

The v0.2.0 technical milestone has been achieved. The qualified pinned
application correction and subsequent fresh upstream eligibility audit
are distinct evidence records. Fresh upstream abstention does not
authorize an unsupported correction or invalidate the pinned result.
Final release-candidate qualification and explicit owner authorization
remain required.

### External contribution qualification

The planned ebook2audiobook Reset accessibility pull request
requires successful Möbius correction qualification as evidence
of cross-application reproducibility.

Revalidate the generated Reset correction against fresh upstream
source before submission. Preserve exact approval, source
fingerprinting, independent runtime acceptance and functional
regression safeguards.

Address substantive reviewer concerns through the contribution
workflow. Upstream submission and acceptance are separate from
formal v0.2.0 release authorization.

BirdNET-Analyzer qualification remains deferred.

### v0.2.0 screen reader scope

Comprehensive manual VoiceOver and automated screen reader validation are deferred beyond v0.2.0 and are not release prerequisites. The [targeted VoiceOver diagnostic](docs/frozen-accessibility-triage.md) provides observations for five controls in a contained session. Comprehensive VoiceOver usability remains unverified. Report browser-validated names, roles, states, keyboard behavior and pointer interaction as browser evidence. The Guidepup pilot, installation, and permissions work remain deferred. Correction eligibility and all other release requirements remain in force.

## Commercial development principles

- Maintain a vendor-neutral and independently useful product architecture.
- Investigate interoperability with established accessibility products and platforms.
- Prioritize measurable remediation accuracy, developer acceptance and time savings.
- Protect proprietary customer source code through local processing options.
- Maintain dependency licensing, security and development provenance records.
- Investigate contributor licensing and intellectual property ownership requirements.
- Pursue external validation, adoption and sustainable commercial opportunities.
- Preserve existing open-source license obligations.


## December 15 release status reconciliation

- v0.2.0 was published as a prerelease on December 13, 2026.
- The bounded v0.3.0 spatial correction technical
  milestone has been achieved.
- Implementation candidate qualification is complete
  across nine platform and Python version combinations,
  including one independently qualified local substitute.
- The ninth hosted configuration remains outstanding
  because of runner availability.
- Final release documentation, exact distribution
  qualification and owner publication authorization
  remain separate gates.
- Existing future capability objectives and external
  contribution requirements remain unchanged.
