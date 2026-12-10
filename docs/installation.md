# Installation

CBPUT requires Python 3.12 or newer.

The initial release is a command-line source-code
accessibility analysis tool.

## Install from a wheel

After obtaining the release wheel:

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
