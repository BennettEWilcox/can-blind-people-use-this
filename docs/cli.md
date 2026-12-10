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
