# Functional naming benchmark

Suite version 1 combines the checksum-pinned ebook2audiobook after snapshot
with versioned competitive fixtures. From the repository root, run:

    PYTHONDONTWRITEBYTECODE=1 PYTHONWARNINGS=error .venv/bin/python -B -W error -m benchmarks.functional_naming

Pass the frozen benchmark directory as the optional positional argument.
The default is ~/cbput-benchmarks/ebook2audiobook. For snapshot setup, see
the [frozen benchmark guide](ebook2audiobook-benchmark.md). The two existing
benchmark commands remain separate and retain their original expectations.

The command emits JSON with the environment, suite version, source checksum,
expected-versus-observed fixture outcomes enforced by the runner, and
per-control findings, callback observations, guards, proxy links, and
recommendation decisions. The versioned [fixture definitions](../benchmarks/functional_naming_cases.py)
record the expected outcomes. The runner uses supplied evidence for the
dynamic playback scenarios. It performs no runtime accessibility checks,
application execution, source modification, or competitor execution.

## Version 1 evidence and outcomes

The frozen source trace distinguishes evidence visible in the source from
behavior that depends on runtime values. None of the five controls receives
a generated name. Human review is appropriate for each.

- Block reset, event line 757. Its lambda forwards the session and a captured
  index. The helper reads original block text and returns a text update when
  the session guard holds. The active block and rendered trigger still need
  verification.
- Deletion cancel, event line 5526. The shared handler is registered without
  a method component, so the source signature supplies a None default.
  The handler includes a path that returns the session to READY. The HTML
  template suggests forwarding from a separate control.
- Deletion confirm, event line 5520. The same handler receives the hidden
  method component. Conditional paths depend on that component's value
  and the session state. No particular deletion target is established.
- Override cancel, event line 5314. The callback has a guarded path that
  resets session status and clears the override field. It also returns
  an HTML hide and clear update.
- Override confirm, event line 5322. Conditional paths can change the
  selected audiobook and return an event increment and UI updates. The
  template suggests click forwarding for both override controls, but the
  actual browser control and its behavior remain unverified.

The 15 competitive fixture cases cover detection, naming adequacy, dynamic
Play/Pause states, confirmation and cancellation, nested decorative images,
indirect callbacks, abstention, and a source-level before-and-after
behavior regression. They establish a reproducible CBPUT baseline.
Comparative metrics, runtime validation, and human intervention measurements
require subsequent runs with authorized tools and independent evidence.
