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

- 0: No findings matched the report criteria and no scan errors occurred.
- 1: One or more findings matched the report criteria.
- 2: Scan, report output or command-line usage error.

Filters change reported findings and the findings-related exit code.
They do not suppress scan errors or change source-file coverage.

A successful exit does not establish that software is accessible.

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
