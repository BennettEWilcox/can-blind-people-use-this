# Initial real-world regression benchmark

## Reference project

ebook2audiobook

https://github.com/DrewThomasson/ebook2audiobook

Upstream accessibility contribution:

https://github.com/DrewThomasson/ebook2audiobook/pull/2288

## Reference revisions

The benchmark uses two source snapshots from
Bennett E. Wilcox's enhanced ebook2audiobook fork.

Before:

fb8bb76a6070d72573943da1498576d05ddc1706

After:

86fb20825155265411f8314bc85cdf2cf0ad9f10

## Reproduce

Obtain the reference snapshots from:

https://github.com/BennettEWilcox/ebook2audiobook

Place lib/gradio.py from each revision in the
before and after subdirectories of a local
benchmark directory.

Run from the CBPUT repository root:

    python -m benchmarks.ebook2audiobook /path/to/benchmark

SHA-256 verification ensures that the expected
source snapshots are being analyzed.

## Verified initial results

| Metric | Before | After |
|---|---:|---:|
| Candidates | 23 | 23 |
| Unresolved | 23 | 5 |
| Remediation evidence | 0 | 18 |
| Scan errors | 0 | 0 |

All 35 automated unit tests passed during
initial validation.

## Interpretation

CBPUT recognized potential remediation evidence
for 18 of 23 symbol-only button declarations
after the accessibility patch.

The remaining five declarations require
additional investigation.

## Limitations

This benchmark does not establish accessibility
compliance or prove that 18 controls are accessible.

The contextual analyzer uses experimental
source-pattern correlation rather than complete
cross-language data-flow analysis.

Framework identification is inferred in these
snapshots because Gradio is imported indirectly.

Manual screen reader verification remains necessary.

The benchmark is a targeted regression case,
not an independent measure of general accuracy.

Reference application source files are not
distributed within the CBPUT repository.
