# General web accessibility benchmark

This benchmark defines 80 predetermined scenarios.
Sprint 11 qualifies 40 executable scenarios and explicitly
defers the remaining 40.

Run from the repository root using a Python environment
with the declared CBPUT dependencies installed:

    python -I -B -W error benchmarks/web_foundation/verify.py \
        --output /tmp/cbput-web-results.json

The output path must not already exist.

Original fixture bytes are stored in fixtures.json and
verified against the SHA-256 values in specification.json.
Fixtures are reconstructed in disposable directories.

The benchmark measures bounded native HTML naming evidence
and analysis coverage. It does not establish WCAG compliance,
browser-computed accessible names, or screen-reader usability.

Deferred scenarios must not be counted as passed.
Changes to frozen expectations require explicit review.
