# CBPUT development status

## Verified baseline on December 10, 2026

The inspected development/v0.2.0 revision was 5534b11f53661e7aae4b14f536151de55d8dd84f, “Implement project-aware correction generation and validation.” It was ten commits past the v0.1.0 tag at bf327b7, for a total of 36 commits. The v0.1.0 tag contains 210 tests. [Testing and continuous integration](docs/testing.md) records successful CI across nine OS and Python combinations at an earlier release-preparation revision.

The pre-handoff inspection verified 351 passing tests on macOS arm64 with Python 3.12.16 in the existing virtual environment. See [AGENTS.md](AGENTS.md) for the strict command. The package and CLI remain at 0.1.0 pending release preparation. The public CLI exposes source scanning. The development branch adds internal structured remediation proposals, validated in-memory edits, callback context, conservative label correction with an approved name, and snapshot-based differential rescanning.

## Real-world benchmark results

Both frozen ebook2audiobook snapshots passed checksum and finding checks under strict Python settings. Each produced 23 findings and zero scan errors. The earlier snapshot had 23 unresolved findings. The later snapshot had five unresolved findings and 18 with source-level naming evidence. The contextual benchmark verified callback evidence for all five remaining controls: one block-reset control and four deletion or override confirmation and cancellation controls.

From the repository root, use the existing virtual environment to run modules benchmarks.ebook2audiobook and benchmarks.remediation_context. Both accept the local frozen snapshot directory. The contextual benchmark runs the frozen comparison first. See the [frozen benchmark guide](docs/ebook2audiobook-benchmark.md) for snapshot setup.

The historical four-application measurement covered ebook2audiobook, AUTOMATIC1111, Text Generation WebUI, and Fooocus. It recorded 638 Python files, 54 high-confidence findings, 36 unresolved findings, 18 with naming evidence, and zero scan errors. See [independent application validation](docs/independent-validation.md) and the [application benchmark guide](docs/application-benchmark.md). The wider benchmarks and runtime screen reader tests were outside the pre-handoff run.

## Structured functional-intent evidence in commit 38

Commit 38 completes the previously unfinished evidence modules. It follows
the documentation-only handoff at 059ddf6.

- Identifier parsing recognizes a small action vocabulary, handles common
  identifier conventions, and records source hints at suggestive strength.
- The collector retains the control finding, original callback expression,
  source lines, and control and callback uncertainties. Event inputs, outputs,
  and parameters supply associated-object evidence without asserting mutation.
- Aggregation retains all evidence and its existing strength. It records
  insufficient evidence, multiple possible actions or targets, and potentially
  opposing actions for the same named target. Confirm or cancel can coexist
  with delete without a conflict designation.
- The collector is exercised directly through its module API. Scanning,
  accessible-name generation, and correction workflows have no integration
  with functional-intent evidence at this stage.

The implementation checkout passed all 373 tests under the strict command on
macOS arm64 using the existing Python 3.12.16 virtual environment. The 22 new
tests include reduced cases based on all five remaining ebook2audiobook
controls. Both frozen benchmark commands passed with the same findings and
callback checks as the earlier baseline. A direct run of the collector on the
five frozen controls also produced suggestive evidence only. The reset
control retained uncertainty about its dynamic element ID and competing
target hints. The two deletion controls retained the hints from their shared
callback and their separate confirm and cancel identifiers.

## Regression planning from user observations

These reports describe screen reader announcements and apparent behavior. The underlying implementation and cause have yet to be independently verified. Use minimized, generalized fixtures to investigate them and record the conditions under which each symptom reproduces.

- During generation, a state-dependent control was announced only as “image” while its apparent function was to stop generation. Inspect its name, role, and focus across the transition into and out of generation. Verify that its announcement communicates the current action and that activation performs it.
- A security-sensitive permission dropdown was announced only as “image.” Inspect whether the trigger communicates its purpose, menu availability, and expanded or collapsed state. Verify keyboard access, focus behavior, and option announcements using a test fixture.
- A Copy control was announced inconsistently as “Copy” or “image.” Activation appeared to occur only when the pointer was over the element announced as “image.” Inspect nested accessible elements and decorative images, identify which element owns the accessible name and action, and compare the pointer hit area with keyboard focus and screen reader activation. Verify that the announced control corresponds to the element that performs the copy action. Reproduce against test content and check the actual result.

## Provisional development sequence

The authorized batch completes local batch policy, bounded callback
investigation, name recommendations, and confidence assessment. Remaining
implementation milestones include correction integration and real-world
naming validation. Each requires further authorization.

## Immediate priorities

The public-source [competitive capability assessment](COMPETITIVE_ANALYSIS.md)
is already committed at c8dbd12. Milestone 39 records that baseline and the
scoped local batch policy in [AGENTS.md](AGENTS.md). The batch covered
callback behavior investigation (40), name recommendations (41), and
confidence and ambiguity assessment (42). Automatic correction integration
is outside this batch. Competitor workflows still await independent
reproduction. The [roadmap](ROADMAP.md) retains the v0.2 release criteria.

## Milestone 40: callback behavior investigation

The internal Gradio investigator retains event and definition lines, maps
direct component inputs and omitted defaults, records shared callbacks, and
tracks source conditions and literal output updates. It reports explicit
hidden controls, unresolved visibility, and JavaScript or chained events as
possible proxy indicators. It does not establish rendered control identity.
Unsupported callback paths retain uncertainty. In the frozen deletion case,
the shared callback receives a default method for cancel and a component
input for confirm. The callback's complex body remains unresolved.

## Milestone 41: accessible-name recommendations

The internal recommendation API can suggest a name for a single modeled
visibility effect or empty-string Textbox update with an explicit, readable
target label. Suggestions retain source evidence. Readable existing names
are preserved at this stage. Hidden or potentially indirect controls,
unsupported effects, missing target labels, and competing effects do not
receive generated names. No source changes are applied.

## Milestone 42: confidence and ambiguity

Recommendation results retain detection confidence, source interpretation,
and recommendation confidence separately. Conflicting or ambiguous effects
go to review, insufficient evidence produces abstention, and a supported
source suggestion still needs rendered verification. Readable names are
retained without claiming that their functional adequacy was established.
Source changes, runtime integration, and upstream work remain outside this
batch. The five frozen ebook2audiobook controls remain without automated
name recommendations because their behavior or control context is unresolved.

The batch validation ran the strict suite and both frozen benchmarks at
each milestone. The final baseline is 398 passing regression tests, with
both frozen benchmarks passing and unchanged expectations.

## Milestone 43: callback body effects

The bounded source trace records return expressions, local value bindings,
attribute and subscript writes, and calls into statically resolved local
helpers. It reports source lines, helper call sites, arguments, and branch
guards. Established means established on the modeled source path.
Conditional and unresolved effects remain separate. These observations do
not expand eligibility for generated names.

## Milestone 44: shared events and modal proxies

Shared registrations expose differences in argument expressions and their
origins. Default-based source pruning under unverified positional bindings
is conditional on that binding assumption. HTML click forwarding and HTML
event outputs are separate observations. The four frozen deletion and
override controls match templated click-forwarding handlers and reference
an HTML output. Those source links do not establish which browser control
receives focus, exposes a name, or performs activation.

## Milestone 45: functional name adequacy

The internal adequacy API distinguishes an observed empty name, an
evidenced opposite action, a name that communicates the evidenced action,
and indeterminate meaning. Explicit state evidence can distinguish Play
from Pause. Labels that differ in style or use a supported synonym can
remain adequate. Unknown targets and unsupported paraphrases remain
indeterminate. A misleading readable name goes to review with its
evidence and receives no automatic replacement.

## Milestone 46: functional naming benchmarks

[Functional naming benchmark](docs/functional-naming-benchmark.md) version 1
combines the five checksum-pinned ebook2audiobook controls with 15
competitive source and supplied-evidence scenarios. It reports callback
provenance, guards, proxy links, and naming decisions. All five frozen
controls require review and receive no generated name. No benchmark
requires a name in the absence of sufficient evidence.

The final validation baseline is 418 strict regression tests, both
original frozen ebook2audiobook benchmarks, and the version 1 functional
naming benchmark. The four milestones leave automatic correction
integration outside the implementation. Runtime control identity and
competitor results still need independent verification.

## Milestone 47: runtime provenance preflight

The local ebook2audiobook checkout matches the frozen after revision and file
checksum but contains existing application data. The read-only preflight
records this distinction and leaves isolation unverified. Browser execution
awaits approval of the optional runtime tools and an isolated app setup.
All five manual screen reader checks are pending. See [runtime validation](docs/runtime-validation.md)
and the [third-party register](docs/third-party-dependencies.md).

## Independent work during the runtime-tool approval pause

CBPUT can export SARIF 2.1.0 for downstream GitHub code scanning using
the local CLI. Source locations use relative URIs and line locations.
The exporter preserves scan failure status. No GitHub workflow, upload,
or hosted code-scanning result has been enabled or verified.

## Runtime harness and browser launch blocker

The optional Playwright and axe-core toolchain is locked and was installed
outside CBPUT after dependency and license review. The surrogate runner
is available. System Chrome and the signed Chrome for Testing Headless
Shell both terminated before creating a browser context with the sandbox
enabled. The stock frozen app launcher was left off. No browser, axe-core,
or manual screen reader results are claimed for the five controls.

## Source recommendation to correction preview

The internal project API reproduces a source-backed naming recommendation
against the current snapshot. It returns a recommendation for review
without executable edits until the caller explicitly supplies that exact
name. On approval, it invokes the existing eligibility, fingerprint, and
differential rescan checks. Even a resulting patch candidate remains a
source preview. No changes are applied and no runtime result is inferred.

The internal review-patch API renders a validated, name-approved proposal as
a Git diff with source, corrected-source and patch fingerprints. Tests
apply only to a disposable copy and verify exact byte reproduction.
See [reviewable patches](docs/review-patches.md).

An independent disposable verifier now requires the exact patch hash,
reproduces the proposal, checks Git application, checks every source hash,
and runs an ordinary before-and-after scan. External application remains
separately gated. Actual runtime verification is still blocked.

## Upstream audit and release checkpoint

The fresh upstream source audit at 18ad1320181bb8d46f5a430212332d860f002397
analyzed 135 Python files, with 24 unresolved source findings and no scan
errors. Existing upstream JavaScript naming evidence requires rendered
verification. No upstream name or source edit was generated.
See the [audit](docs/upstream-audit.md) and
[v0.2 release checkpoint](docs/v0.2-release-checkpoint.md). Local validation
stands at 432 strict tests and both original frozen benchmarks. Runtime and
manual screen reader work, cross-platform testing, and upstream acceptance
steps remain open.

The headless browser failed before rendering even when launched directly on
a data URL. Chromium's Mach-port bootstrap check-in was denied. This
supports an execution-boundary diagnosis pending a supervised desktop
comparison. The [runtime handoff](docs/runtime-validation.md) records an
offline browser probe and the exact isolation, dependency, listener,
fixture, and VoiceOver prerequisites for the later Mac mini run.

SafariDriver and native Safari 27.2 are present. No automation setting
was enabled and no native session was started. The offline probe and
surrogate support the pinned Playwright WebKit engine as a separate
alternative. The pinned WebKit 2388 binary was provisioned in isolated
scratch storage and signature checks passed. The offline probe aborted
before creating a context. No WebKit browser assertions, axe-core scans,
or VoiceOver checks ran. These alternatives leave runtime verification
gates open.

Further browser launches are deferred after macOS displayed unexpected-quit
notifications. Installed browser tools and diagnostic logs were copied to
private durable workspace storage outside the repository. The
[supervised troubleshooting procedure](docs/runtime-validation.md#supervised-troubleshooting-quick-procedure)
covers SafariDriver, a controlled desktop versus Codex comparison, and
the unchanged runtime release gates.

The source distribution includes the optional browser harness source and
its npm manifest and lockfile. The wheel remains a Python distribution
without browser tooling. Local packaging was checked offline using the
existing build backend and pinned Python dependencies.

The existing GitHub CI matrix now invokes the strict regression command
and carries warning and bytecode settings into test subprocesses. The
matrix and action versions are unchanged. This configuration was reviewed
locally and has not been run on hosted workers at this revision.

The supervised Chromium offline probe passed in the Mac desktop login
session on December 10, 2026. Chromium 159.0.8154.59 rendered the probe and
exited 0 with its sandbox enabled. This supports the execution-boundary
diagnosis for the Codex-side failure. The surrogate, frozen app, axe-core
checks, and VoiceOver verification have not run.

The supervised frozen-app runner is ready for a prepared loopback instance
and a completed fixture recipe. It verifies source identity, process
scope and before-state, requires case-specific activation confirmation,
and records browser semantics, axe-core findings, focus and before/after
behavior separately. Configuration and syntax checks passed; no live
frozen app execution or VoiceOver result is claimed.

The local `review-correction` CLI exposes the approved-name preview,
reviewable patch export, and exact-hash verification and application to a
new disposable Python source copy. It never overwrites the source checkout,
an existing patch file or an existing copy destination. Runtime-dependent
corrections remain gated by evidence.

The v0.2 roadmap statuses now distinguish completed local workflows from
release gates. On a seeded fixture in a separate disposable checkout, the
CLI proposed “Hide Details,” exported and verified the approved patch,
and a strict differential rescan went from 25 findings to 24 without
altering any original upstream observation. Rechecks of AUTOMATIC1111,
Text Generation WebUI and Fooocus identified no eligible real correction.
See [independent validation](docs/independent-validation.md) and the
[upstream audit](docs/upstream-audit.md).

The supervised frozen-app runner rejects an explicit Headless Shell
binary. Use installed desktop Chrome or the pinned headed WebKit build
so an operator can set up each fixture in a visible browser. The offline
probe remains a separate check.

The independent eligibility follow-up recovered project-import evidence
for AUTOMATIC1111 and mutable registry event hints for Text Generation
WebUI. The hints improve triage only; correction eligibility is unchanged.
All real findings remain withheld. See [independent validation](docs/independent-validation.md#correction-eligibility-follow-up).

The local GitHub SARIF handoff documents complete-scan exit handling,
least-privilege upload activation, and hosted result checks. No workflow
was activated. The source archive and wheel were rebuilt and checked
offline with the existing build backend and scanner dependencies. The
browser and hosted integration steps remain separate approval gates.

## Dialog proxy detection follow-up

Source review now identifies non-semantic forwarding markup, multiple
forwarding sites and repeated literal element IDs. These findings support
human review. They do not establish runtime identity or authorize automatic
changes.

Supervised Chromium on the frozen application verified pointer behavior for
Block Reset, Deletion Cancel and Confirm, and Override Cancel. Override
Confirm reached the editor in block-preview mode. Audio resumption and
VoiceOver remain outstanding. A separate synthetic Gradio fixture verified
that inert internal proxies did not appear in Chromium's accessibility tree
or accept focus, while the visible buttons forwarded one backend event each
and focus returned to the opener.

### Review-only dialog template specialization

The generator derives literal markup from the source. It can specialize a
private, single-parameter template with directly traceable literal callers,
simple equality branches, and a bounded interpolated fallback. The selected
context must map to one forwarding action and source-backed callback, with
independent outcome evidence. The guarded edit preserves the existing
template for other contexts. Unknown arguments, aliases, repeated selected
callers and conflicting evidence require review. The capability produces
source edits for review outside automatic correction application.

The frozen application's modal template is nested and reached through
additional functions and external status mappings. The bounded resolver
abstains for those controls. The separate, hand-authored prototype remains
the source of corrected browser evidence. At the tested viewport its three
button crops and sampled browser pointer hits matched the originals.
VoiceOver recognition and full Override Confirm resumption remain pending.

The template argument tracer also follows bounded direct wrapper calls in a
shared lexical scope, including nested definitions, single-use stable
string bindings and parameter forwarding. Its source trace records call,
assignment, parameter and literal locations. Cycles, unsupported branches,
ambiguous bindings, and exhausted traversal limits cause abstention. A
generated fixture edit preserved the other rendered contexts byte for byte.
The fresh frozen checkout still produced no edits. Its mutable session
lookups and multi-argument rendering calls remain outside the trace, and
Override Confirm still lacks verified audio resumption.

The caller trace tracks one selected positional parameter through bounded
multi-argument templates and wrappers. It leaves sibling values
uninterpreted and refuses sibling expressions that may perform work at the
call site. Plain mutable reads with literal keys may be recorded as unresolved
source evidence. A separate corroboration API can match a controlled
runtime run to its source fingerprint, caller and expression, bounded
template rendering, forwarding target and callback location. Uniqueness,
event count and observed outcome are run-specific observations. They do
not resolve other runtime states or grant correction eligibility.

### Roadmap and research checkpoint

The [roadmap research checkpoint](docs/roadmap-research-checkpoint.md)
records the pre-1.0 release convention, web and screen reader scope,
public adoption evidence, and automation and licensing questions.
The proposed frozen-dialog path starts with a bounded state assignment
and renderer trace, then requires independent before-and-after evidence.
This checkpoint adds no runtime tooling or correction behavior.

### Local v0.2.0 licensing transition

The v0.2.0 source and package metadata use AGPL-3.0-only for CBPUT
Core. Existing MIT grants and attribution remain in effect for earlier
revisions and releases. The planned CBPUT Spatial component uses
AGPL-3.0-only for public distribution. Alternative commercial licensing
is available for Spatial only, subject to a separate written agreement.
The public notice grants no additional rights. Commercial agreements
and acceptance of external contributions requiring commercial
relicensing rights remain deferred.
Public pushes and publication remain on hold pending approval.

### Coordinated correction transaction staging

The experimental transaction API previews fingerprinted byte edits across an
explicit file scope, including auxiliary JavaScript and CSS. It reuses the
single-file overlap and Python validation logic. The approved manifest binds
the before and after bytes, modes, and required validation checks. The API
stages privately, rechecks baseline and candidate bytes, and publishes a
completion record only after the supplied validators pass. A failure
discards the owned stage and leaves the baseline untouched. This API is not
connected to automatic correction or the existing single-file CLI.

The frozen deletion dialog shares Cancel across audiobook, voice and
custom-model contexts. Supervised Chromium runs verified all three with
synthetic fixtures. Each Cancel closed its dialog, forwarded one event,
and preserved the target and neighboring fixtures byte for byte. The
voice and custom-model runs used normal session restoration, with the
exact synthetic selection verified in the UI before activation.

A fresh disposable checkout reproduced the conditional forwarding
candidate and shared deletion callback. CBPUT's observation correlator
could not bind the three observed outcomes to the nested renderer and its
mutable session contexts. The generator withheld the edit. A coordinated
correction still needs a source-backed mapping for all affected contexts
or a proven context-specific guard. No generated transaction was staged
and no corrected browser result is claimed. The earlier hand-authored
prototype remains separate evidence. VoiceOver and Guidepup remain
deferred for v0.2.0. Override Confirm remains ineligible.

### Bounded dialog state correlation

The dialog observation correlator can now identify the last literal write
before a matching renderer read in the same lexical block. It retains
write, read and caller provenance and rejects observations that contradict
that literal. Unsupported state flows still require independent evidence.

In a fresh checkout of the frozen source, all three Deletion Cancel contexts
remained ineligible. The status value comes from an imported mutable mapping.
Localized message formatting intervenes between the write and the renderer
call. The nested renderer uses that state in a conditional branch to build
the forwarding selector. CBPUT cannot yet prove this complete chain or bound
the impact on other dialog contexts. The review generator withheld the edit.

Strict validation passed 478 tests and both original frozen benchmarks.
A strict source scan of the independent AUTOMATIC1111, Text Generation WebUI
and Fooocus checkouts found no eligible alternative correction. Existing
source parse errors remain visible in those scans.

### Product workflow requirements

The [product workflow requirements](docs/product-workflow-requirements.md)
record independently selectable operations, resumable checkpoints, correction
review, application and publication approvals, and screenshot evidence.
They leave current release acceptance and Core/Spatial boundaries in place.

### Revised v0.2.0 validation scope

Manual VoiceOver and automated screen reader validation are deferred and
are not v0.2.0 release prerequisites. VoiceOver behavior has not been
independently verified. The Guidepup research and separate approval plan
are retained for later development. Continue requiring applicable source,
browser accessibility tree, keyboard, pointer, visual, callback and
functional regression evidence. The browser results do not establish
screen reader usability. Existing correction eligibility and all other
release acceptance requirements remain in force.

### Release readiness and planning

The [release readiness checkpoint](docs/v0.2-release-checkpoint.md)
records the bounded four-application Gradio investigation, outstanding
acceptance work, and sequencing options. The
[prioritized backlog](docs/backlog.md) records the Deletion Cancel
correlation estimate and accessible local AI coding environment objective.
Capacity-based Agile sprints apply immediately, including
development preceding publication.

### Pre-v0.2.0 accessibility investigation

The [frozen accessibility triage](docs/frozen-accessibility-triage.md)
records the targeted VoiceOver evidence, modal paint and keyboard
analysis, and real-world correction eligibility checks. Preserve sampled
hover recognition while addressing naming and focus problems. A fresh
source analysis withheld Block Reset and found no editable Upload Remove
finding. A follow-up isolated replay confirmed the later-page reset
mismatch through navigation, callback and save. A separate replay
distinguished Gradio's row delete and clear paths. The contained browser
follow-up stopped before Chromium launch because the host rejected the
sandbox profile. Release acceptance remains incomplete and existing
gates remain in force.

The [Block Reset integrity replay](docs/frozen-block-reset-integrity.md)
extended the page trace through the frozen SQLite save and reload path.
It verified that a reset result can replace current text under another
block's stable ID. The stored original and neighboring records were
preserved. This is a functional defect independent of the observed
accessible naming problem. The supervised browser follow-up reproduced
the wrong reset and confirmed the wrong text persisted after preview
close. Supervised Terminal applied the existing containment profile
without changes.

### December 11 evening sprint

CBPUT can now generate both named native action edits for review when two
independently verified forwarding targets belong to the same direct Gradio
HTML literal. An incomplete pair, an ambiguous callback, or additional
container content prevents a pair edit. The output preserves the event
forwarding and does not change modal lifecycle or establish visual parity.
Existing eligibility for the frozen nested renderer remains unchanged.

The upstream Block Reset correction was prepared separately. Its focused
tests exercise stable identity, stale callbacks, and save and reload.
Full corrected GUI verification is pending. The upstream contribution
does not change CBPUT's release acceptance or publication requirements.

The upstream correction then passed contained Chromium validation.
Sequential keyboard focus reached Reset, Space restored Block 15, and
closing the preview preserved the original persisted text for Blocks 0,
14 and 15. Audio synthesis and other platforms were outside that check.

A second review increment can join two independently verified edits in
one closed shared-template branch. It uses the existing source trace,
requires the entire two-action container and preserves every other
rendered context. Unknown callers and the frozen nested renderer remain
ineligible. Runtime validation still governs approval of a real edit.

Literal paired review also accepts the explicit Gradio HTML `value`
argument. Its source check still rejects duplicate argument sources,
expanded keyword arguments, and dynamic markup.

The offline dialog fixture review exposed a malformed opening button tag
in the shared markup helper. The correction preserves the tag boundary,
and the regression parses both buttons and verifies their native type,
accessible names, click forwarding and decorative child attributes.
Earlier source-only assertions did not establish valid HTML.

Paired dialog review now verifies that both action offsets belong to
parsed HTML outside comments, inert templates, raw text and unsupported
contexts. The direct-literal path requires an exact mapping back to source
bytes. Both direct and shared-template review abstain when active markup
cannot be established. This source check leaves rendered verification
and automatic correction eligibility requirements in place.

## December 12 pre-release evidence checkpoint

The paired synthetic Chromium probe verified native button naming,
keyboard activation, seven pointer samples per action, pixel parity, and
one forwarded event per action. Focus entry, isolation and restoration
were verified with an existing native dialog in a separate synthetic
fixture. The frozen real-application correction remains ineligible.

Three nested-renderer regressions cover a supported wrapper that
corroborates one observed state, a conditional markup return that
prevents source binding despite a direct assignment, and competing
branch assignments. Even corroborated state leaves the correction
withheld. The strict suite passed 491 tests, both original frozen
benchmarks, and the functional naming benchmark. See the
[release checkpoint](docs/v0.2-release-checkpoint.md) for remaining gates.

A later December 12 packaging check found two source distribution inputs
missing from the archive. The nested dialog fixture and the policy test's
AGENTS.md are now explicitly included. Distribution verification checks
test inputs byte for byte alongside the existing license and metadata
checks. The extracted source distribution passed all 491 strict tests,
and the unpacked wheel reported version 0.2.0 and generated local SARIF
for the pinned upstream source. The [upstream audit](docs/upstream-audit.md)
records the release-candidate evidence checklist and playback naming lead.

The overnight release-critical block compared Play/Pause naming at the
pinned upstream revision with a separate contributor change. The exact
JavaScript replayed with a synthetic DOM reproduced the fixed Play
attribute on the pinned revision and the Play/Pause transition on the
fork. The approved disposable application runtime could not be restored
from the remaining local material. No real application or browser ran.
The [upstream audit](docs/upstream-audit.md#playpause-source-comparison)
records the evidence boundary. No generated correction was eligible.

B006 independently confirmed stale Play naming during actual playback
on the pinned upstream revision. The existing contributor revision
exposed Play and Pause appropriately in the same contained Chromium
procedure, including the reused slot on page two. The result is
attributed to the contributor change. CBPUT returned manual review and
generated no edit. See the [upstream audit](docs/upstream-audit.md#supervised-playpause-validation).

B007 rechecked correction eligibility across all 24 findings in the
pinned upstream audit. Eighteen IDs are covered by an existing naming
map, and no finding passed the supported recommendation and literal
edit path. Existing dialog evidence did not resolve the shared renderer
boundary. The [upstream audit](docs/upstream-audit.md#eligibility-recheck-for-the-pinned-audit)
records the disposition. No correction was generated and no additional
browser run was needed for this eligibility screen.

B008 retrieved upstream main read-only and repeated the audit from the
0.2.0 wheel built at the accepted CBPUT checkpoint. The upstream SHA,
24 finding identities and zero scan errors matched the prior audit.
The wheel, source archive, and extracted strict suite passed locally.
No eligible generated correction was found. See the
[upstream audit](docs/upstream-audit.md#release-candidate-audit-on-december-12-2026)
for exact revisions and remaining platform qualification.

B009 repeated the alternative application screen from read-only,
source-only Whisper-WebUI and Voice-Pro checkouts. The folder controls
and refresh factory remain outside current correction eligibility.
No application ran and no patch was generated. See the
[release checkpoint](docs/v0.2-release-checkpoint.md#source-only-follow-up-on-two-alternative-applications).

S01 added a bounded constructor provenance proof for explicit local import
chains used by repeated Gradio controls. It leaves the direct literal edit
gate conservative when an unconditional direct import cannot be proved.
The pinned constructor benchmark records the source chain and edit refusal.

S02 added bounded source evidence for a repeated Gradio button family
connected to an existing naming map. The source proof and locale
fallback proof are staged separately from an explicitly approved name,
a generated transaction and independent acceptance. The existing
direct literal edit path is unchanged. The generated Reset candidate
changes only the existing map and its approved default locale entry.
The source differential preserves unrelated findings. Appearance,
tooltip behavior and runtime acceptance are independently gated.

Independent contained validation qualified the generated Reset name and
standard tooltip on a pinned ebook2audiobook revision. The English
fallback was verified in the French interface. Browser evidence
confirmed pointer and keyboard activation, visual preservation and
stable logical records across pagination. Play and Reset share the
application's existing tooltip persistence after keyboard collapse.
The pinned qualification is separate from the final fresh upstream audit.

## Independent support checkpoint — December 12, 2026

Owner-operated Terminal procedures independently reproduced
the existing single-file source-correction workflow.

The synthetic fixture produced two unresolved findings.
CBPUT recommended Hide Details from the callback effect.
After explicit name and patch-hash approval, disposable
application reduced findings to one.

Four invalid correction requests were rejected. Original
and corrected source fingerprints were independently
verified.

No production source changes were made during this exercise.

This checkpoint establishes source-level reproduction,
not final release acceptance. Rendered behavior, visual
preservation, spoken accessibility, and coordinated
transaction rollback were outside its scope.

## December 13 release qualification checkpoint

### Technical milestone

The v0.2.0 technical milestone has been achieved through
independent qualification of a generated naming-map correction
on a pinned real application.

The approved Reset block text correction preserved the existing
naming mechanism, standard tooltip, applicable visual properties,
pointer and keyboard activation, pagination behavior and stable
logical record identity within the tested conditions.

The fresh upstream audit analyzed 135 Python files, reported
24 unresolved source findings and recorded zero scan errors.
Changed nested naming-map ownership exceeded the supported proof
boundary, so correction generation was withheld.

See the [upstream audit](docs/upstream-audit.md) for the separate
revision-specific evidence and remaining contribution requirements.

### Cross-platform portability

Hosted qualification initially exposed Windows failures involving
default fixture decoding and CRLF source representation.

The correction explicitly decodes the affected UTF-8 fixture,
preserves canonical license and byte-sensitive fixture contents,
and translates normalized comparison positions without changing
raw source edit offsets or fingerprints.

Four additional regression tests cover relevant portability
conditions and refusal on unsupported transaction platforms.

The integrated development revision
`f0d5c45a50932d2df747935b232aeeb8031de90f`
passed all 518 local strict regression tests.

[Hosted qualification run 49162662721](https://github.com/BennettEWilcox/can-blind-people-use-this/actions/runs/49162662721)
passed all nine Linux, macOS and Windows configurations across
Python 3.12, 3.13 and 3.14.

Platform-specific transaction skips remain intentional.
Unsupported descriptor-relative filesystem operations fail closed.
Hosted regression success does not establish unrestricted Windows
transaction support.

### Release and subsequent development scope

Final exact-revision distribution qualification, documentation
reconciliation and explicit owner publication authorization remain
outstanding.

Generalized spatial correction is the required technical milestone
for v0.3.0. Detection alone does not establish that capability.

Second-application correction qualification and fresh upstream
contribution preparation remain separate from v0.2.0 publication.

Comprehensive screen reader validation remains deferred.
Earlier development entries describe historical checkpoints;
the amended roadmap governs current release requirements.

## v0.3.0 spatial evidence checkpoint

Development starts from the v0.2.0 release revision. The
[spatial evidence contract](docs/spatial-evidence.md) distinguishes
source leads, rendered geometry, pointer receivers, accessible
properties and functional outcomes. The optional runtime utilities
now include a bounded pointer sampling helper with synthetic regression
coverage. Real-application defects and corrections require separate,
independent verification before qualification.

The next qualification increment added a regression fixture showing
that pointer interception alone cannot distinguish deliberate shielding
from an obstruction. The independent browser procedure also separates
focus-driven reveal, functional activation and unrelated editor behavior
from geometry measurements. Actual application qualification remains open.

The subsequent spatial qualification increment keeps matched
pointer-trial outcomes separate from defect and correction decisions.
An independently operated synthetic Chromium run established pointer,
keyboard, inert background and focus-reveal controls. The real
application milestone remains open pending contained component evidence.

### Static horizontal spacing correction checkpoint

The bounded Spatial planner uses independently reviewed target pairs,
computed gaps, and qualified trial states to select a minimum supported
static utility. The planner requires a uniquely correlated literal class,
checks source, stylesheet, lockfile and runtime artifacts, and emits an
exact-byte edit through the existing patch and transaction infrastructure.
Dynamic or competing gap classes, inconsistent geometry, adequate spacing,
and unverified state coverage are ineligible. The planner depends on
independent ownership and layout review. It does not infer these from
the class token. Synthetic tests cover failed validation rollback and
evidence changes after transaction preparation. Real application
acceptance requires rebuilding from the approved source edit and
independent browser verification.

A disposable React component qualification used the planner to derive a
two-CSS-pixel gap increase from independently measured undersized
neighboring targets. The generated edit was rebuilt from source. Paired
Chromium checks across 16 modeled contexts confirmed the intended
spacing, unchanged target dimensions, label fit, button glyphs,
accessible properties, and tested activation behavior. Focused pointer
and keyboard reorder checks preserved effect identity and parameters in
collapsed and expanded states. The exact approved transaction passed
independent acceptance. Deliberately stale evidence and a failed
validator were rejected without retaining a checkout. These results
cover the qualified component states and Chromium. Full application,
WebKit and screen reader behavior remain outside this evidence.

## December 15 v0.3.0 qualification checkpoint

The implementation candidate
`a41771ac2f57f15fa90a771765189a15fdf7e40e`
was qualified on December 15, 2026.

- 525 strict Python regression tests passed locally.
- Nine dedicated JavaScript spatial regression tests passed.
- Both frozen ebook2audiobook benchmarks passed with
  unchanged fixture fingerprints.
- The functional naming benchmark passed.
- Wheel and source distribution qualification passed,
  including installation and dependency resolution.
- Eight GitHub-hosted platform configurations passed.
- macOS ARM64 with Python 3.13.18 passed independent
  local qualification, including all 525 Python tests.

The remaining hosted macOS Python 3.13 configuration
was cancelled three times before runner assignment.
GitHub reported hosted runner acquisition failure and
macOS ARM64 capacity constraints.

All nine operating system and Python version combinations
have supporting test evidence, but only eight passed
through the hosted workflow.

On December 15, 2026, the project owner accepted
independent local macOS Python 3.13 qualification
as a documented substitute for the unavailable
hosted configuration for this release. This does
not constitute a successful ninth hosted job.

[Hosted qualification run](https://github.com/BennettEWilcox/can-blind-people-use-this/actions/runs/49468206091)

These results apply to the implementation candidate.
Final documentation integration and exact-release
distribution verification remain separate requirements.

Comprehensive native application and screen reader
accessibility remain unverified.

The v0.2.0 prerelease was published on December 13, 2026.
Earlier entries describing its pending publication are
historical checkpoints.

The v0.3.0 implementation milestone is achieved within
the documented Spatial scope. Publication remains
subject to final release qualification and explicit
owner authorization.

## December 15, 2026: Native HTML naming milestone

Assignment S11-A6 achieved bounded native HTML naming
analysis in the isolated web-foundation development
checkout.

Three HTML naming rules are active. Indeterminate
evidence is preserved as separate review observations
in text, JSON, Markdown and SARIF.

Strict coverage rejects indeterminate evidence.
Existing Python discovery counters and correction
eligibility remain unchanged.

Local qualification:

- 649 strict Python regression tests passed.
- All 47 original HTML integration specifications passed.
- Five additional void-element recovery tests passed.
- Nine spatial JavaScript regression tests passed.
- Both frozen application benchmarks matched their
  previously accepted results exactly.
- Sixteen independent integration checks passed.
- Eighteen independent architecture and web coverage
  checks passed.

The original implicit-radio-label false positive was
diagnosed and corrected at the source representation
layer. Original failure evidence and acceptance
assertions were preserved.

The published v0.3.0 baseline remains unchanged.
Development changes remain uncommitted.

This milestone establishes bounded static native HTML
naming analysis, not comprehensive web accessibility,
computed browser names or automatic HTML corrections.

## December 16 v0.3.1 release preparation

Sprint 11 was accepted on December 15, 2026.

The accepted development candidate contains structured analysis
coverage, generalized analyzer dispatch, bounded native HTML
naming analysis and a portable general web benchmark.

Qualification preserved 649 Python regression tests, nine spatial
JavaScript regression tests, both frozen legacy benchmarks, and
40 applicable web benchmark scenarios with 657 reconciled checks.

Sprint 12 prepares the alpha release without expanding the
accepted functionality. Distribution and cross-platform release
qualification remain separate from implementation acceptance.
