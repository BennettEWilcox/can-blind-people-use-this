# Independent application validation

CBPUT was evaluated against three independently developed
Gradio applications on December 10, 2026.

Engine revision: ed4a6fb

Environment: Apple M4 Mac mini, macOS arm64,
Python 3.12.16.

No target application code was executed.

## Initial results

| Project | Python files | Findings | Errors | Seconds |
| --- | ---: | ---: | ---: | ---: |
| AUTOMATIC1111 | 213 | 0 | 0 | 0.928 |
| Text Generation WebUI | 97 | 14 | 0 | 0.544 |
| Fooocus | 192 | 0 | 0 | 1.118 |
| Total | 502 | 14 | 0 | 2.590 |

All 14 findings were high-confidence unresolved findings.

## Repository revisions

AUTOMATIC1111:

https://github.com/AUTOMATIC1111/stable-diffusion-webui

82a973c04367123ae98bd9abdf80d9eda9b910e2

Text Generation WebUI:

https://github.com/oobabooga/text-generation-webui

c93f8871239550de2ccfe1e95d469aa82616f07e

Fooocus:

https://github.com/lllyasviel/Fooocus

ae05379cc97bc4361ec8b4ec90193dab21be763f

## Independent coverage review

A separate AST inventory was used to compare button-like
constructors with CBPUT findings.

AUTOMATIC1111 contained 52 direct gr.Button calls and
eight literal symbol-only ToolButton candidates.

ToolButton inherits from FormComponent and gr.Button.
The initial CBPUT engine did not recognize this subclass.

Text Generation WebUI contained 139 direct gr.Button
calls and 14 literal symbol-only button candidates.
All 14 candidates were identified by CBPUT.

Fooocus contained nine direct gr.Button calls and no
literal symbol-only button candidates in the inventory.

## Identified coverage limitations

- Custom component subclasses.
- Imported component subclasses.
- Labels supplied through static variables.
- Reusable component factory functions.
- Alternative accessible naming implementations.
- Dynamic and unspecified button labels.

The independent inventory is not exhaustive and does
not establish a complete ground truth for accessibility.

## Contribution opportunities

Text Generation WebUI findings concern chat deletion,
character and user profiles, instruction templates,
prompt deletion, model refresh, presets and grammar
management.

AUTOMATIC1111 candidates concern image saving, archive
saving, image transfer, upscaling and image interrogation.

Existing tooltip and JavaScript implementations require
investigation before proposing corrections.

## Limitations

High confidence refers to recognition of the source-code
pattern, not confirmation of a runtime accessibility bug.

No runtime screen reader verification was performed.

Zero findings do not establish accessibility.

Python SyntaxWarning messages were observed in target
source files. No scan errors occurred.

Target repositories were not modified.

## Component recognition expansion

Subsequent development added recognition of supported
Gradio button subclasses and uniquely assigned literal
label constants.

The expanded engine produced the following results:

| Project | Python files | Findings | Errors |
| --- | ---: | ---: | ---: |
| ebook2audiobook | 136 | 23 | 0 |
| AUTOMATIC1111 | 213 | 16 | 0 |
| Text Generation WebUI | 97 | 15 | 0 |
| Fooocus | 192 | 0 | 0 |
| Total | 638 | 54 | 0 |

The original frozen ebook2audiobook benchmark continued
to pass without changes to its expected results.

All 210 automated tests passed locally.

Subclass recognition remains conservative and does
not establish complete Python runtime semantics.
Imported constants, arbitrary factory functions,
module-qualified subclasses and comprehensive
control-flow analysis remain expansion opportunities.

The additional findings require runtime verification.

## v0.2 checkpoint on the independent benchmark revisions

The benchmark repositories listed above were cloned into disposable local
checkouts. Originals were preserved. No application or browser was run.

| Project | Python files | Findings in two normal-warning diagnostic runs | Strict scan files analyzed | Strict scan source errors |
| --- | ---: | ---: | ---: | ---: |
| AUTOMATIC1111 | 213 | 16 | 210 | 3 |
| Text Generation WebUI | 97 | 15 | 96 | 1 |
| Fooocus | 192 | 0 | 190 | 2 |

The diagnostic passes were repeatable with no scan errors, and Python
reported invalid escape warnings in the six files rejected by the strict
passes. Strict mode was retained for CBPUT regression and correction
validation. The strict source scans retained all 31 findings in the files
they could analyze. No eligible patch was identified: AUTOMATIC1111's
16 detections lacked a uniquely resolved control context for this
workflow, Text Generation WebUI's 15 went to review, and Fooocus had no
detected candidates. These limits prevent a demonstrated correction on the
unmodified independent applications. No benchmark expectation or target
source was edited to obtain a candidate.
