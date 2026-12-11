# Contributing to CBPUT

Contributions that improve screen reader accessibility,
analysis reliability and the accessibility of CBPUT
itself are welcome.

## Development setup

Create a Python environment using Python 3.12 or newer.

Install the project:

    python -m pip install -e .

Run the automated tests:

    python -m unittest discover -s tests -v

## Analysis contributions

When adding or modifying detection rules:

1. Describe the accessibility barrier.
2. Identify the supported source-code pattern.
3. Include positive detection tests.
4. Include negative tests for accessible alternatives.
5. Include regression tests for relevant edge cases.
6. Document known limitations.
7. Run the complete automated test suite.

Prefer conservative, explainable analysis over
unsupported assumptions about runtime behavior.

## Accessibility contributions

When using CBPUT to investigate another project:

1. Review the source-code finding.
2. Investigate existing accessible naming mechanisms.
3. Verify the rendered control where practical.
4. Test with an appropriate screen reader.
5. Prepare a focused correction.
6. Verify the corrected behavior.
7. Follow the target project's contribution guidelines.

Do not submit automated findings as confirmed
accessibility defects without appropriate verification.

Avoid mass-generated issues and pull requests.

Respect project maintainers, existing contribution
policies and third-party software licenses.

## Reporting problems

Useful reports include:

- CBPUT version.
- Operating system and Python version.
- A minimal reproducible source example.
- Expected and actual analysis results.
- Relevant screen reader observations.

Do not include confidential source code, credentials,
personal information or other sensitive data.

## Accessibility of CBPUT

CBPUT should itself be usable by screen reader users.

Accessible documentation, meaningful output,
keyboard operation and independent use are important
development objectives.

Automated tests complement, but do not replace,
manual accessibility verification.

## Licensing

CBPUT Core v0.2.0 and the planned CBPUT Spatial component use
[AGPL-3.0-only](LICENSE) for public distribution. Existing MIT grants
for previous releases and revisions remain in effect. See the README
for the Spatial-only alternative licensing notice.

You can file issues, provide accessibility observations, and discuss
ideas. Acceptance of external contributions that require commercial
relicensing rights is deferred while contribution terms are reviewed.
Submitting code or documentation during this period grants no
additional commercial relicensing rights under this policy.
