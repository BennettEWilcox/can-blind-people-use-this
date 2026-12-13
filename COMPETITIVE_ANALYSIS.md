# CBPUT competitive capability assessment

## Scope and verified CBPUT baseline

This document consolidates the December 10, 2026 public-source assessment. The CBPUT baseline is commit 07fbba404384e86946d0e5806a429e5aaf5a1277. At that revision, all 373 strict regression tests and both frozen ebook2audiobook benchmarks passed. These are CBPUT source-analysis results. No competitor workflow was independently reproduced for this assessment, and comparative performance remains unmeasured. [Development status](DEVELOPMENT_STATUS.md)

## Documented competitor capabilities

- Evinced describes Autopilot as a CI workflow that detects, proposes and tests fixes, and presents them for developer approval. Harness is described as an interactive build-test-fix tool, and Resolve as reproducing, fixing, and rechecking previously reported issues. The Web MCP documentation separately describes browser analysis, remediation guidance, and verification checkpoints. Verify edition and access, framework and state coverage, the approval workflow, and which checks substantiate its correction claims. [Autopilot](https://get.evinced.com/autopilot) · [Evinced workflow overview](https://evinced.com/blog/the-end-of-guessing/) · [Web MCP server documentation](https://developer.evinced.com/mcp-servers/web-mcp-server/)
- accessFlow Code Agent documents GitHub pull-request reviews and scheduled repository scans that can open pull requests with suggested fixes. It lists vanilla HTML and JavaScript, React, and Next.js. Verify the scope of source changes, rendered and behavioral validation, and repository data handling. [accessFlow Code Agent overview](https://support.accessibe.com/hc/en-us/articles/37026392065682-accessFlow-Code-Agent-overview)
- Deque documents static linting through axe DevTools Linter and describes analysis, remediation assistance, and guided tests in its coding-agent toolkit. Verify capabilities and access by edition and version, including which checks use deterministic rules and which require AI services. [axe DevTools Linter](https://www.deque.com/axe/devtools/linter/) · [axe accessibility toolkit for coding agents](https://github.com/dequelabs/axe-accessibility)

## Emerging projects and published research

- AccessibilityAI's README describes a beta prototype that scans, proposes fixes, and rescans after application. Check the implemented fix and verification paths, external service requirements, and licensing for the version evaluated. [AccessibilityAI repository](https://github.com/groundlogic-ai-source/accessibility-ai)
- a11y-agent's README describes a remediation and recheck workflow with rollback for certain regressions. Reproduce the reported behavior and establish what its checks cover, especially whether they capture functional naming errors or behavioral changes. Verify implementation maturity and license terms at the evaluated revision. [a11y-agent repository](https://github.com/simple2226/a11y-agent)
- The CodeA11y research paper describes a Copilot extension that suggests accessible code and prompts developers to complete manual validation. The evaluation is author-reported. Check artifact availability, licensing, and reproducibility before using it as a benchmark comparator. [CodeA11y paper](https://arxiv.org/abs/2502.10884)

## Unresolved comparison questions

- Can each tool trace a rendered control to the action and object it affects, recommend state-dependent names, and explain uncertainty? Test indirect callbacks and technically valid but misleading names.
- Does the output provide source edits, runtime changes, or author guidance? Check edit provenance, approval controls, preservation of unrelated behavior, and the independence of verification.
- Confirm version, edition, availability, supported frameworks, local or offline operation, proprietary-source handling, CI and enterprise integration, and licensing for each evaluated configuration.
- Keep axe-core, Accessibility Insights, eslint-plugin-jsx-a11y, TPGi ARC, and JAWS Inspect in scope where relevant. Verify how their evidence can support a vendor-neutral workflow.

## Potential CBPUT differentiation

Competing offerings already describe workflows that combine detection, remediation, validation, and automated pull requests. Evaluate these proposed differentiators against demonstrated capabilities before drawing competitive conclusions.

1. Deterministic, framework-aware investigation of functional intent.
2. Traceable evidence connecting interface elements to application behavior.
3. Detection of misleading accessible names as well as missing names.
4. Preservation of existing names that adequately communicate function.
5. Conservative correction eligibility and explicit handling of uncertainty.
6. Local operation without mandatory LLM services.
7. Correlation of source code, rendered accessibility semantics, and actual application behavior.

Future releases may investigate optional AI-assisted analysis. The deterministic core should remain independently useful, and AI-generated conclusions require independent verification.

## Commercial positioning and evidence

Position CBPUT as an accessibility engineering and remediation platform. The proposed value is a workflow that investigates application source code, establishes functional intent where the evidence supports it, generates appropriate corrections, and independently validates accessibility and behavioral outcomes.

Use the competitive benchmarks to test these hypotheses and measure the effort required from developers and accessibility specialists.

Commercial readiness should include independently reproducible case studies, measured remediation accuracy, documented limitations, enterprise integration, security assessment, and third-party licensing compliance. Under the subsequent v0.2 licensing decision, CBPUT Core uses
AGPL-3.0-only. Existing MIT grants remain effective for earlier revisions
and releases. Keep proprietary services optional.

Public market-position claims require supporting evidence.

## Architectural responsibilities

Use these six responsibilities to guide future module boundaries. The current implementation can retain its existing structure.

1. **Detection.** Identify potentially inaccessible interface elements.
2. **Functional investigation.** Trace callbacks, data relationships, application behavior, and relevant interface states.
3. **Remediation decisions.** Determine whether a correction is needed and establish the appropriate accessible semantics.
4. **Correction generation.** Produce minimal, reviewable source edits.
5. **Independent validation.** Verify source integrity, rendered semantics, application behavior, and accessibility regressions.
6. **Delivery.** Produce reports, patches, and regression tests, and prepare upstream contributions for explicit authorization.

## Framework strategy

Keep Gradio as the primary v0.2 framework. Demonstrate reliable functional investigation and remediation in Gradio before expanding framework coverage. Future adapters should reuse shared evidence, remediation, and validation structures wherever practical.

## Technology integration and runtime validation

Reuse mature accessibility technologies where they meet CBPUT's needs. Prioritize Playwright for browser automation and axe-core for automated rendered accessibility checks as candidate independent validation components for v0.2. Playwright documents running axe scans alongside browser tests. [Playwright accessibility testing guide](https://playwright.dev/docs/accessibility-testing) · [axe-core repository](https://github.com/dequelabs/axe-core)

Proposed validation workflow:

1. Establish a baseline of rendered accessibility findings.
2. Correlate source findings with rendered controls.
3. Generate and review proposed source corrections.
4. Verify the corrected accessible names, roles, and states.
5. Exercise the relevant application behavior before and after correction.
6. Rescan for remaining or newly introduced defects.
7. Preserve reproducible before-and-after evidence, including application revisions, tool versions, configuration, and reproduction steps.

### Independent validation requirements

Require verification independent of the component recommending the correction. Keep separate evidence for:

- Source-level observations.
- Inferred functional intent.
- Proposed accessible semantics.
- Rendered accessibility properties.
- Observed application behavior.
- Actual screen reader experience.

Passing an automated scan establishes the outcome of the checks performed. Functional correctness, naming accuracy, and complete accessibility conformance require additional evidence. [Playwright guidance on automated and manual accessibility testing](https://playwright.dev/docs/accessibility-testing#introduction)

For future native desktop assessment, investigate using the operating systems' existing accessibility infrastructure through macOS Accessibility APIs, Windows UI Automation, and Linux AT-SPI.

## Dependency and licensing policy

Preliminary license classifications for review:

- Playwright — Apache-2.0.
- axe-core — MPL-2.0.
- Tree-sitter — MIT.
- eslint-plugin-jsx-a11y — MIT.

Before adopting a component, verify the exact version, applicable license texts, transitive dependencies, and redistribution obligations. Introduce a third-party dependency and license register during v0.2. Apply the subsequent AGPL-3.0-only licensing decision while
preserving historical MIT grants. Keep the deterministic core
independently usable. Prefer optional runtime validation dependencies.

## Competitive benchmarking strategy

During v0.2, establish a versioned benchmark suite that evaluates CBPUT and competing accessibility technologies against equivalent scenarios. Define expected outcomes in advance, including where to preserve an existing name, abstain, or flag a regression.

Include these cases:

- Missing accessible names and symbol-only controls.
- Readable but functionally misleading names and adequate existing names that should remain unchanged.
- State-dependent controls such as Play/Pause.
- Confirmation and cancellation dialogs.
- Nested decorative images and actionable elements.
- Indirect callback relationships.
- Ambiguous or insufficient functional evidence.
- Corrections that introduce unintended regressions.

Measure detection precision and recall, functional naming accuracy, unnecessary corrections, appropriate abstention, behavioral preservation, independent validation results, human intervention required, and processing time. Set numerical performance targets only after collecting baseline measurements that support them.

Record documented competitor capabilities separately from independently reproduced results. Evaluate commercial products only through authorized access, trials, or demonstrations. Label scenarios that could not be tested and record the reason.

Preserve versioned fixtures, expected outcomes, tool versions and configurations, execution environments, reproduction procedures, and observed results so comparisons can be repeated and audited.

## Roadmap adjustments and assessment conclusions

Continue the current development direction and retain the existing module structure. The assessment recommends these refinements:

- Keep Gradio as the primary v0.2 framework and prioritize functional interpretation over adding detection rules.
- Preserve deterministic local operation and explicit evidence provenance. Investigate misleading accessible names alongside missing names.
- Establish competitive benchmark fixtures and a third-party dependency and license register during v0.2.
- Prioritize Playwright and axe-core as candidates for independent runtime validation.
- Preserve the existing ebook2audiobook release acceptance requirements.
- Retain native desktop accessibility assessment within v0.7.

The next implementation milestone remains callback behavior investigation. The milestones that follow are autonomous accessible-name generation, confidence assessment, correction integration, and real-world validation. Development remains paused pending documentation validation and explicit authorization to resume.

Revisit competitive research before v0.3 framework expansion and again before v0.9 commercial readiness.

See the [roadmap](ROADMAP.md) for the release acceptance criteria and native desktop research scope.
