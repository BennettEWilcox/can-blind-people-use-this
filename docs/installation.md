# Installation

CBPUT requires Python 3.12 or newer.

The initial release is a command-line source-code
accessibility analysis tool.

## Install from a wheel

For the published MIT-licensed v0.1.0 wheel:

    python -m pip install cbput-0.1.0-py3-none-any.whl

## Install from source

From the CBPUT repository root:

    python -m pip install .

## Verify installation

    cbput --version
    cbput --help
    cbput scan --help

## Analyze a project

    cbput scan path/to/project

## Generate a Markdown report

    cbput scan path/to/project --format markdown --output report.md

## Build distribution packages

With uv installed, run from the repository root:

    uv build

This produces a wheel and source distribution.

## Dependencies

CBPUT uses Tree-sitter and the Tree-sitter JavaScript
grammar for JavaScript syntax analysis.

Target applications and their dependencies do not
need to be installed or executed.

## Compatibility

Local validation has been performed on macOS arm64
with Python 3.12.

The continuous integration workflow defines additional
Windows, Linux and Python-version compatibility tests.

Cross-platform support remains subject to successful
execution of that workflow.

## Publication

Package-index publication is separate from building
and installing a local distribution.

CBPUT has not yet been published to PyPI.

## Limitations

Static source analysis cannot certify accessibility.

Review findings and verify rendered controls using
appropriate screen readers.

Verify the v0.2 distribution license metadata and bundled notices from the
repository root. Pass the actual source archive and wheel paths:

    python -m tests.test_distribution_license dist/cbput-0.2.0.tar.gz dist/cbput-0.2.0-py3-none-any.whl

## Version 0.2.0 development candidate

The v0.2.0 development branch declares AGPL-3.0-only
licensing. Earlier MIT-licensed releases retain their
existing permissions.

For an authorized local v0.2.0 wheel build, install the
actual generated wheel into a separate Python environment.

    python -m pip install /path/to/cbput-0.2.0-py3-none-any.whl

Verify the installed commands:

    cbput --version
    cbput --help
    cbput scan --help
    cbput review-correction --help

A successful local installation does not establish
publication or final cross-platform compatibility.

Complete distribution licensing, dependency, and
installation checks before release.
