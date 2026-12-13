# Testing and continuous integration

CBPUT uses Python unittest for automated regression
testing.

Run the complete suite from the repository root:

    python -B -W error -m unittest discover -s tests -v

Compile the source and tests:

    python -m compileall -q cbput tests

## Continuous integration

The GitHub Actions workflow defines a test matrix
covering Ubuntu Linux, macOS and Windows with Python
3.12, 3.13 and 3.14.

Each job installs CBPUT, checks dependencies, compiles
the source, runs the automated tests and verifies the
installed command-line entry point.

Jobs have read-only repository permissions and a
15-minute timeout.

The workflow runs on pushes to main, pull requests
and manual dispatch.

## Current validation status

Local development and testing have been performed
on an Apple Silicon Mac using Python 3.12.16.

At the component expansion checkpoint:

- 210 automated tests passed at this historical checkpoint.
- Four real-world applications were analyzed.
- 638 Python source files were analyzed.
- 54 high-confidence findings were reported.
- 36 findings remained unresolved.
- 18 findings contained remediation evidence.
- No scan errors occurred.

The December 13 portability checkpoint
`f0d5c45a50932d2df747935b232aeeb8031de90f` passed 518 local strict
tests and all nine jobs in [run 49162662721](https://github.com/BennettEWilcox/can-blind-people-use-this/actions/runs/49162662721).
Windows fixture decoding and CRLF source handling were fixed. Tests
that require unavailable safe descriptor-relative filesystem APIs
retain their platform-specific skips. The correction API refuses
unsupported transaction operations. A new revision requires a
separate hosted qualification result.

## External application benchmarks

External application benchmarks are not part of
routine continuous integration.

See:

- ebook2audiobook-benchmark.md
- application-benchmark.md
- independent-validation.md

External application source is not bundled with CBPUT.

## Accessibility validation

Automated source analysis and cross-platform unit
tests do not establish runtime accessibility.

Screen reader usability requires separate evidence. Comprehensive
manual and automated screen reader qualification is deferred beyond v0.2.0.

CBPUT does not execute target application code
during source analysis.

## Initial cross-platform validation

The first GitHub Actions run, 48500444831, evaluated
commit feccb423f88499b53ecc118b9d4f8d0444c71ef1.

All six Linux and macOS configurations passed across
Python 3.12, 3.13 and 3.14.

All three Windows configurations reported the same
test infrastructure problems:

- An implicit platform-default encoding prevented
  writing an emoji-containing source fixture.
- Two Git discovery assertions assumed POSIX-style
  path separators.

The corrections specify UTF-8 fixture encoding and
normalize relative paths in test assertions.

No detection rules or expected finding results were
changed to accommodate these failures.

GitHub Actions dependencies were also updated to
Node.js 24-based versions.

Successful cross-platform execution after these
corrections remains subject to the subsequent CI run.

## Successful cross-platform validation

GitHub Actions run 48501026313 completed successfully
on December 10, 2026, evaluating commit
d2b6c20761e904d4c279facf640df6413fbb69c0.

All nine configurations passed:

| Platform | Python 3.12 | Python 3.13 | Python 3.14 |
| --- | --- | --- | --- |
| Linux | Pass | Pass | Pass |
| macOS | Pass | Pass | Pass |
| Windows | Pass | Pass | Pass |

The validation matrix executed the 210-test suite
across nine environments.

Package installation, dependency checks, source
compilation and CLI verification also succeeded.

The Windows fixture encoding and path assertion
corrections resolved the previously reported failures.

Validation run:

https://github.com/BennettEWilcox/can-blind-people-use-this/actions/runs/48501026313

These results apply to the tested revision and
runner configurations. Runtime assistive technology
testing remains a separate requirement.

## Independent CLI reproduction

December 12, 2026.

An owner-operated synthetic source fixture independently
reproduced the supported correction workflow through the
public CLI.

The exercise verified:

- Functional recommendation of Hide Details.
- Exact-name approval and patch export.
- Independent SHA-256 verification.
- Disposable source application.
- Reduction from two unresolved findings to one.
- Preservation of the unrelated finding.
- Incorrect hash and name rejection.
- Existing destination protection.
- Changed functional intent rejection.
- Original source integrity.

This exercise supplements automated regression tests.
It does not replace final candidate testing, runtime
verification, or cross-platform qualification.

Previously successful platform configurations remain
historical evidence until repeated for the final candidate.


## December 12 S01 engineering checkpoint

- 503 strict regression tests passed.
- Both frozen ebook2audiobook benchmarks passed.
- The functional naming benchmark passed.

These are development-checkpoint results, not final
release-candidate or cross-platform acceptance results.
