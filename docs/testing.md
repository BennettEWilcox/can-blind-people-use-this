# Testing and continuous integration

CBPUT uses Python unittest for automated regression
testing.

Run the complete suite from the repository root:

    python -m unittest discover -s tests -v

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

- 210 automated tests passed.
- Four real-world applications were analyzed.
- 638 Python source files were analyzed.
- 54 high-confidence findings were reported.
- 36 findings remained unresolved.
- 18 findings contained remediation evidence.
- No scan errors occurred.

The cross-platform matrix is planned validation.
Successful execution on GitHub-hosted runners must
be confirmed before claiming cross-platform support.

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

Manual testing with VoiceOver, NVDA and other
screen readers remains necessary.

CBPUT does not execute target application code
during source analysis.
