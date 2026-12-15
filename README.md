# Can Blind People Use This?

**Catch and correct issues that prevent blind, visually impaired, and other screen reader users from using your software.**

Accessibility bugs are software bugs.

Can Blind People Use This? (CBPUT) is an experimental,
framework-aware static source-code analyzer focused on
screen reader accessibility.

CBPUT helps developers identify potential accessibility
barriers, understand their impact, and investigate
appropriate remediation before releasing software.

## What Problem Does CBPUT Address?

Screen readers, such as Apple’s VoiceOver, NVDA and JAWS, enable blind and visually impaired individuals to interact with software by communicating the contents and functions of user interface elements through synthesized speech or refreshable Braille displays.

A sighted user may intuitively recognize a trash can icon as a delete button, a magnifying glass as a search button, or a circular arrow as a refresh button. Without appropriate accessibility information, however, a screen reader may announce these elements simply as “button,” read an ambiguous symbol, or otherwise fail to communicate their intended purpose.

CBPUT is designed to help developers identify buttons and other visual interface elements that may not produce meaningful, intuitive descriptions when encountered by screen reader users.

By analyzing application source code, CBPUT identifies potential accessibility barriers, explains their impact and recommends corrective measures. The objective is to enable screen reader users to understand and operate software interfaces as independently and intuitively as their sighted counterparts.

The initial release focuses specifically on Gradio button accessibility, establishing a foundation for broader interface and framework support in future releases.

### Practical Examples

| Visual element | Potential inaccessible announcement | Intended accessible announcement |
| --- | --- | --- |
| 🗑️ Trash can | Button | Delete file, button |
| 🔍 Magnifying glass | Button | Search, button |
| 🔄 Circular arrow | Clockwise arrows, button | Refresh list, button |
| 💾 Floppy disk | Floppy disk, button | Save document, button |

These are illustrative examples rather than recorded screen reader test results.

## Project Origins

CBPUT grew out of firsthand experience identifying and correcting accessibility barriers in open-source software using VoiceOver on macOS.

The project was inspired by the development process behind a successful accessibility contribution to ebook2audiobook, introducing accessible names for icon-only interface buttons. That work combined manual screen reader testing, source-code investigation, implementation and upstream contribution.

The accessibility update was accepted and merged through [pull request #2288](https://github.com/DrewThomasson/ebook2audiobook/pull/2288).

CBPUT formalizes and automates portions of that investigative process. A reproducible benchmark demonstrates a reduction from 23 unresolved findings to five, with remediation evidence detected for 18 findings.

Automated accessibility analysis should be informed by the experiences of people who rely on assistive technology. CBPUT complements human testing rather than replacing it.

## Development status

CBPUT is an alpha-stage command-line application. Version 0.3.0
adds a reviewed static spacing planner in Spatial. The planner
generated a correction on third-party source and passed independent
component-level Chromium qualification. See the
[release notes](docs/releases/v0.3.0.md) for the supported scope and
remaining verification. Version 0.2.0 introduced the
[contextual remediation workflow](docs/releases/v0.2.0.md).

Initial analysis focuses on Python applications using
Gradio, with experimental cross-language analysis of
JavaScript accessible naming mechanisms.

## Current capabilities

- Detect empty and symbol-only Gradio button labels.
- Recognize supported framework aliases and imports.
- Resolve supported project-local imports and reexports.
- Recognize supported Gradio button subclasses.
- Resolve uniquely assigned literal label constants.
- Analyze supported JavaScript accessible naming patterns.
- Correlate component IDs, callback outputs and JavaScript inputs.
- Distinguish unresolved findings from detected remediation evidence.
- Report source locations, confidence, impact and remediation guidance.
- Generate text, JSON, Markdown and SARIF reports.
- Review and export patches for eligible source corrections with exact approval.
- Use optional tooling for independent browser accessibility validation.
- Filter findings by confidence and remediation status.
- Respect Git source boundaries and ignored files.
- Apply configurable per-file source size limits.
- Operate locally without paid APIs or AI services.
- Analyze source without executing target application code.

## Installation

Python 3.12 or newer is required.

From the repository root:

    python -m pip install .

Alternatively, install a locally built or downloaded
release wheel. For the published MIT-licensed v0.1.0 release, use:

    python -m pip install cbput-0.1.0-py3-none-any.whl

Verify installation:

    cbput --version
    cbput --help

See [Installation](docs/installation.md) for details.

## Quick start

Analyze a project:

    cbput scan path/to/project

Analyze an individual source file:

    cbput scan path/to/file.py

Generate a JSON report:

    cbput scan path/to/project --format json

Save a Markdown report containing high-confidence
unresolved findings:

    cbput scan path/to/project --format markdown --confidence high --status unresolved --output report.md

Existing output files are not overwritten.

See [Command-line usage](docs/cli.md) for more options.

## Reviewable source corrections
CBPUT can investigate supported controls and recommend
accessible names based on established functional intent.

Review a finding:

    cbput review-correction /path/to/project --file app.py --line 3

When sufficient evidence exists, explicitly approve the
recommended name before exporting a reviewable Git patch.

Application requires separate approval of the exact patch
SHA-256 fingerprint and takes place in a disposable source
copy. The original project remains unchanged.

Unsupported or ambiguous corrections are withheld.

See [reviewable patches](docs/review-patches.md) for the
complete approval and verification workflow.

Source verification does not establish runtime accessibility
or authorize deployment or upstream submission.

## Example

Given this source code:

    import gradio as gr

    gr.Button("!")
    gr.Button("Save document")

CBPUT reports the symbol-only button as a potential
accessible naming barrier.

The descriptive button does not trigger the current rule.

## Current rule

CBPUT-GR001 identifies supported Gradio button
constructions with empty or symbol-only visible labels.

The finding references WCAG 4.1.2, Name, Role, Value.

A finding does not establish a WCAG violation.

An unresolved finding means that the analyzer did not
identify a supported remediation pattern. It does not
prove that an accessible name is absent at runtime.

Detected remediation evidence likewise does not prove
that a control is accessible.

## Validation

At the initial release preparation checkpoint:

- 210 automated regression tests passed locally.
- Four real-world applications were analyzed.
- 638 Python source files were analyzed.
- 54 high-confidence findings were reported.
- 36 findings remained unresolved.
- 18 findings contained remediation evidence.
- No scan errors occurred.

| Application | Python files | Findings |
| --- | ---: | ---: |
| ebook2audiobook | 136 | 23 |
| AUTOMATIC1111 | 213 | 16 |
| Text Generation WebUI | 97 | 15 |
| Fooocus | 192 | 0 |
| Total | 638 | 54 |

Zero findings do not establish accessibility.

These results represent specific repository revisions
and the current analysis coverage.

## Initial case study

The ebook2audiobook regression benchmark compares
source code before and after an accessible naming
contribution.

The benchmark identifies 23 symbol-only controls
in both snapshots.

Before the contribution, all 23 findings are unresolved.
After the contribution, 18 contain supported remediation
evidence and five remain unresolved.

This represents a 78.3 percent reduction in unresolved
findings within the scope of the benchmark.

The upstream contribution is documented in:

https://github.com/DrewThomasson/ebook2audiobook/pull/2288

## Testing and compatibility

The v0.3.0 implementation candidate passed 525 strict
Python regression tests, nine dedicated JavaScript
spatial regression tests, both frozen ebook2audiobook
benchmarks and the functional naming benchmark.

| Platform | Python 3.12 | Python 3.13 | Python 3.14 |
| --- | --- | --- | --- |
| Linux | Hosted pass | Hosted pass | Hosted pass |
| macOS | Hosted pass | Local ARM64 pass | Hosted pass |
| Windows | Hosted pass | Hosted pass | Hosted pass |

The macOS Python 3.13 hosted job was cancelled before
runner assignment because of hosted infrastructure
availability. Independent local qualification passed
using Python 3.13.18.

Platform-specific transaction restrictions remain in
effect. These results do not establish comprehensive
runtime or screen reader accessibility.

See the [v0.3.0 release notes](docs/releases/v0.3.0.md)
for qualification scope and limitations.

Run the strict automated Python test suite:

    python -B -W error -m unittest discover -s tests -v

## Documentation

- [Installation](docs/installation.md)
- [Command-line usage](docs/cli.md)
- [Testing](docs/testing.md)
- [ebook2audiobook benchmark](docs/ebook2audiobook-benchmark.md)
- [Application benchmarking](docs/application-benchmark.md)
- [Independent application validation](docs/independent-validation.md)
- [Development roadmap](ROADMAP.md)
- [Contributing](CONTRIBUTING.md)

## Limitations

CBPUT is not a comprehensive accessibility auditor.

Static analysis cannot certify accessibility or
WCAG compliance.

The current release supports a narrow set of
framework-specific source patterns.

Dynamic application behavior, arbitrary component
factories, complex inheritance, complete control-flow
analysis and unsupported frameworks remain outside
the current coverage.

Manual screen reader testing and runtime verification
remain necessary.

## Project direction

CBPUT aims to support an accessible development
workflow in which developers can discover potential
barriers, investigate their causes, prepare corrections
and verify improvements.

Future development will explore additional web
frameworks, enterprise and ERP applications,
GitHub integration and an accessible graphical
interface.

## Author

Bennett E. Wilcox

## License

CBPUT Core v0.3.0 is licensed under the [GNU Affero General Public License, version 3 only](LICENSE) (AGPL-3.0-only). The Python package contains Core and the bounded Spatial planner.

CBPUT Spatial is a component for hitbox assessment, correction, and spatial validation. Its public license is AGPL-3.0-only. Alternative commercial licensing for CBPUT Spatial is available subject to a separate written agreement. This notice grants no additional rights. A Spatial agreement does not waive obligations for use or distribution of Core under the AGPL.

The MIT permissions already granted for earlier releases and revisions remain in effect. See the [historical MIT notice](LICENSES/MIT-legacy.txt) and [third-party notices](THIRD_PARTY_NOTICES.md).

Copyright (c) 2026 Bennett E. Wilcox.

## Maintainer

Bennett E. Wilcox (bucketlesshead)

[GitHub profile](https://github.com/BennettEWilcox)
