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
