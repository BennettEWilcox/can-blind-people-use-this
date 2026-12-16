# Command-line interface

Scan a Python source file or project directory:

    cbput scan path/to/project

Generate machine-readable JSON:

    cbput scan path/to/project --format json

Generate a Markdown report:

    cbput scan path/to/project --format markdown

Focus on unresolved high-confidence findings:

    cbput scan path/to/project --confidence high --status unresolved

Save a Markdown report to a new file:

    cbput scan path/to/project --format markdown --output report.md

Configure the maximum individual source-file size:

    cbput scan path/to/project --max-source-mib 20

The default source-file limit is 10 MiB.

Existing output files are never overwritten.

## Exit codes

- `0`: No reported findings.
- `1`: Reported findings.
- `2`: Scan, output or usage error.
- `3`: Unsupported or unavailable analysis, or incomplete
  coverage or indeterminate evidence rejected by strict
  coverage mode.

Finding filters change reported findings and the
findings-related exit code. They do not change source
coverage or suppress review observations.

An exit code of zero does not certify accessibility.
A review-only report may return zero in default mode.
Use strict coverage when indeterminate evidence should
fail an automated qualification gate.

## Analysis coverage

CBPUT reports available-check coverage independently of
findings in text, JSON, Markdown and SARIF reports.

Coverage statuses:

- `complete`: All candidate source files were analyzed
  using the available checks.
- `partial`: Some candidate files were analyzed and others
  were unsupported.
- `unsupported`: Candidate files were identified but none
  were supported by the available analyzer.
- `no_applicable_sources`: No applicable candidate files
  were discovered.
- `error`: Discovery or analysis encountered errors.

Coverage includes aggregate and per-language candidate,
analyzed, unsupported and failed file counts.

The existing files-discovered and files-analyzed fields
retain their established Python-specific meanings.
The aggregate coverage fields should be used when
evaluating mixed-language projects.

Active rules describe analyzers that completed execution,
not comprehensive coverage of accessibility requirements.

### Current language limitations

Python analysis provides bounded Gradio button naming
checks and contextual remediation evidence.

HTML analysis provides bounded native button, hyperlink
and supported form-control naming evidence.

Both `.html` and `.htm` extensions are supported
case-insensitively. Existing Python analyzer eligibility
remains limited to lowercase `.py`.

CSS, standalone JavaScript, JSX, TypeScript and TSX are
recognized as candidate languages but do not yet have
standalone accessibility analyzers.

Recognition does not establish semantic analysis support.

See [HTML naming analysis](html-naming.md) for the
supported rules, evidence classifications and limits.

### Review observations

HTML naming analysis distinguishes supported naming
evidence, absence of supported evidence, and indeterminate
evidence.

Indeterminate evidence is reported as a review
observation, not as a confirmed finding.

Observations include the rule, source location, state
and reason. Source columns are one-based UTF-8 byte
coordinates.

JSON reports expose observations in the `observations`
array. SARIF reports preserve them in the run-level
`properties.observations` array, rather than creating
finding records for them.

Text and Markdown reports identify observations as
requiring review.

Observations survive confidence and remediation-status
finding filters.

### Strict coverage

Use:

    cbput scan ./project --strict-coverage

By default, partial coverage retains the findings-related
exit code of zero or one.

Strict coverage returns exit code three when source
coverage is partial or an indeterminate observation
remains, including when findings have been filtered out.

Unsupported input and projects without applicable sources
return exit code three regardless of strict coverage mode.

Scan and output errors retain exit code two and take
precedence over incomplete coverage and uncertainty.

SARIF execution success describes scan execution,
not comprehensive analysis coverage or accessibility
compliance. Formal SARIF schema validation remains
outside the current qualification evidence.

## Accessibility

Plain text is the default report format. Reports use descriptive
labels rather than relying on color or visual formatting alone.

Markdown reports use headings and descriptive lists for navigation.
JSON supports downstream automated analysis.

Manual screen reader verification remains necessary.

## SARIF export

Generate a local SARIF 2.1.0 report for a GitHub code-scanning workflow:

    cbput scan . --format sarif --output cbput.sarif

Scan the checkout root to keep source paths relative to the repository.
The report uses a source-root URI and may contain an absolute checkout
path or diagnostic paths. Review the report before sharing. Exit code 1
still means that a report was generated with findings. Exit code 2
indicates an incomplete scan or an output or usage error.

GitHub code scanning can consume SARIF in a separately approved workflow
with the required repository permissions. CBPUT exports locally and does
not authenticate or upload. These entries describe potential source-level
accessibility barriers. [GitHub SARIF support](https://docs.github.com/en/code-security/reference/code-scanning/sarif-files/sarif-support)

## Review a source correction

    cbput review-correction /path/to/project --file app.py --line 3

The command reports one finding's recommendation or reason for abstention.
See [reviewable patches](review-patches.md) for exact name and patch-hash
approval, export, and source-only verification. Scan reports and local
remediation commands do not submit changes to GitHub.

For an approved repository workflow, see the
[GitHub code-scanning handoff](github-code-scanning.md), including exit-code
handling and the pre-upload review.

## Analyzer execution metadata

The aggregate analyzed-source count includes all
successfully analyzed candidate languages. The legacy
files_discovered and files_analyzed counters remain
Python-specific.

Active rules identify rules belonging to analyzers that
successfully completed analysis of at least one source,
including successful analyses with no findings.

Analyzer-specific coverage limitations reflect successful
analyzer execution. Unsupported sources and unsuccessful
analysis do not independently establish active rules.

Finding filters preserve coverage and active-rule metadata.

The JSON rules_implemented field is retained for legacy
compatibility and is not a per-scan success indicator.

See [Internal analyzer architecture](analyzer-architecture.md)
for the dispatch contract and current limitations.
