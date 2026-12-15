# Spatial accessibility evidence contract

The v0.3.0 milestone requires a generalized correction of a real
third-party spatial defect and independent before-and-after verification.
A previously reported defect may serve as calibration. Novel discovery
is valuable and is not a release gate.

## Evidence stages

1. **Detection.** Source leads, browser geometry, automated rule results,
   and sampled hit receivers inform investigation. A nominal element
   dimension, bounding rectangle, hit receiver, or accessibility-tree node
   cannot establish the defect alone.
2. **Defect confirmation.** Independently reproduce a meaningful failure
   on the original revision. Identify the intended control and outcome,
   the UI state, what the user can reach, and any exceptions or intentional
   behavior. Preserve relevant counterexamples and alternate mechanisms.
3. **Correction eligibility.** Prove which source declarations own the
   affected rendered instances and bound the impact of the proposed edit.
   Retain adequate semantics, intended appearance, and unrelated behavior.
   Prefer application mechanisms already in use.
4. **Authorization.** Bind the owner-approved exact correction and scope
   to fresh source and patch fingerprints. Use an isolated transaction.
   Production application and publication require their own authorization.
5. **Independent acceptance.** Repeat the original scenario after the edit.
   Compare functional outcomes, visible bounds and content, accessibility
   properties, pointer and keyboard operation, focus, and unrelated controls.
   Preserve rollback evidence. Author-side utilities and synthetic tests
   are infrastructure evidence. A passing synthetic run does not accept
   a real-app correction.

## Investigation records

| ID | Investigation | Required separate observations |
| --- | --- | --- |
| SP001 | Insufficient effective target size | Measure the intended hit region and neighbors in CSS pixels. Evaluate size, spacing, applicable exceptions and observable targeting problems. A nominal square or finite sample cannot establish total area. |
| SP002 | Pointer interception | Identify the intended control, actual receiver and containing layer at named points. Correlate with pointer dispatch and intended or unintended effect. Record transient overlay state, clipping, deliberate modal shields and pointer-transparent decoration. |
| SP003 | Visually hidden keyboard-accessible control | Establish visibility, focus sequence, focus indication, reveal-on-focus behavior and whether operation is possible and intended. Preserve intentional skip links or other accessible alternatives. |
| SP004 | Clipped interactive descendant | Identify the clip boundary or scroll context. Compare partial and fully attainable states before inferring that target pixels or actions are inaccessible. |
| SP005 | Accessibility-tree and effective geometry discrepancy | Record browser or platform AX bounds if the interface exposes them, units and coordinate transforms. Compare separately with rendered, clipped and hit-tested geometry. AX presence does not establish hit testing or spoken recognition. |
| SP006 | Inconsistent input activation | Exercise relevant real pointer, keyboard and applicable touch input with equivalent state and fixture resets. Verify which control acted, event count, outcome and focus. Programmatic activation is a separate diagnostic. |

## Provenance and abstention

Record repository revision, paths, content fingerprints and spans,
including declared component, interaction wiring, layout owner and
implicated style or clipping ancestor. Bind a unique runtime target and
actionable owner to source through concrete instance IDs or another
reproducible mapping. Record page, component state, landmark or slot,
viewport, CSS units, zoom, scroll, engine and tool versions, build and
fixture fingerprints, ownership proof and expected outcome. Keep raw
observations and derived judgments distinct.

Record nominal dimensions, rendered fragments, independently assessed
visible region, sampled pointer receivers, AX representation or bounds,
and activation results as different fields. Report missing data as
unverified. Do not infer target size from the convex hull of hits or
infer that descendants share an event owner.

Abstain when the mapping, geometry, coordinate frame, intended behavior,
exceptions, or effect on shared instances cannot be established. Also
abstain when focus, semantics, interaction, licensing, isolation or exact
approval cannot be preserved. Treat stale source or runtime evidence,
unstable overlays, unaddressed alternate input paths, and inconsistent
results as investigation gaps.

## Tooling

Use the existing independent Playwright harness and preserve browser
sandboxing and application isolation. Playwright actionability checks
cover visibility, stability and whether the chosen target receives
events. A single successful locator action leaves other points and
modalities untested. Avoid forced actions when establishing reachability.
[Playwright actionability](https://playwright.dev/docs/actionability)

For target size, reuse the applicable axe-core rule and record the actual
version, exceptions and whether the result was a violation or requires
review. Keep automated findings separate from user-visible effect and
before-and-after acceptance. A 48-pixel design target is a calibration
choice, not a universal minimum.
[Deque target-size rule](https://dequeuniversity.com/rules/axe/4.10/target-size)

The optional `samplePointerReceivers` helper can run with
`locator.evaluate(samplePointerReceivers, points)` on a uniquely bound
DOM target. Supply named viewport CSS points based on the scenario,
such as glyph center, padding, edges and neighboring controls.
This first collector reports layout fragments and topmost hit receiver
relationships. It does not move the pointer, perform actions, calculate
effective target area, infer a defect, or report accessibility-tree bounds.
It abstains in framed, non-document-root, detached and nondefault visual
viewport coordinate contexts. Resolve those contexts separately.

Issue histories may describe the same problem in functional terms, such
as a control that cannot be clicked. Issue-search comparisons can suggest
a reporting disparity. Different queries, labels, repositories and
reporting behavior prevent interpreting the observations as a
population-level defect rate.

## Decorative interception and functional controls

Compare a named point that falls on intended interactive content with
an unobstructed reference point for the same action in the same run
and layout state. Include a positive control that demonstrates the
action can complete. Test responsive layouts, wrapping, scrolling,
and theme states independently when they affect geometry. For text
selection, record the actual DOM selection anchor and focus, whether
selection extended, and whether both endpoints remained in the expected
text. A rectangle overlap, a different hit receiver, or a transparent
gradient alone does not demonstrate an impediment. Reserved empty
padding and intentional shields are separate negative controls.

The optional pointer trial comparison reports a matching pair's measured
outcomes or insufficient observations. A miss and an unexpected receiver
are concurrent observations. Establish causality independently by tracing
the receiving layer, intended selection or activation, and the behavior
of neighboring controls. Evaluate legitimate interaction on descendants
and any deliberate modal, drag, focus-reveal or scrolling behavior before
proposing a change.

Consider pass-through styling only when a reproduced failure is linked
to a uniquely identified decorative layer. Prove that the layer has no
legitimate activation or pointer-driven lifecycle and that interactive
descendants can retain their existing event, focus and visibility
semantics. Preserve source and style ownership through all renderer
contexts. Abstain for ambiguous cascades, intentional shielding, unknown
descendant interaction, newly reachable background actions or missing
before/after evidence. Exact approval and a disposable transaction still
gate any change. Validate unchanged appearance, geometry, keyboard
operation, pointer effects, names, focus indication and unrelated content
in every supported condition.


## Supported static spacing correction

The internal spacing planner supports a uniquely owned, literal
horizontal gap utility in an independently reviewed nonwrapping layout.
It derives the smallest supported gap that clears the measured conflict
between two undersized adjacent targets. The chosen value must have
independent trial evidence in each supplied state. The planner refuses
ambiguous utilities, arbitrary class syntax, adequate spacing, and
states with inconsistent or unresolved measurements.

The caller supplies trusted ownership, measurements and scope review.
The exact transaction binds the edited source and the retained
stylesheet, dependency lock and baseline and trial reports. Hash
matching does not independently prove the caller's source mapping,
CSS cascade conclusions, layout coverage or artifact interpretation.
Exact transaction approval and independent acceptance still apply.
There is no general source scanner or CLI correction for this pattern.

The third-party component qualification rebuilt a generated source
edit, compared 16 original and corrected Chromium configurations and
separately exercised keyboard and pointer reordering. It demonstrates
the bounded correction capability. Full Tauri, WebKit and native
screen reader behavior were outside that validation scope.
