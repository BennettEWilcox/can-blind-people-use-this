# Internal analyzer architecture


Current status: the architecture described below was
originally qualified in assignment S11-A4. The S11-A6
implementation now activates bounded native HTML naming
analysis. Earlier references to HTML being unavailable
or to synthetic-only second-analyzer qualification
describe the earlier architecture checkpoint.


## Purpose

CBPUT separates source-language recognition, analyzer
availability, source eligibility, analyzer execution,
and reporting.

Recognition of a language does not imply that CBPUT
implements accessibility checks for that language.

The analyzer registry is an internal implementation
contract, not a stable public plugin API.

## Language capabilities

The default registry recognizes Python, HTML, JavaScript,
JSX, TypeScript, TSX, and CSS.

Python is the only production analyzer currently enabled.

HTML, JavaScript, JSX, TypeScript, TSX, and CSS remain
recognized but unsupported by the production scanner.

Python recognition is case-insensitive, but existing
lowercase .py eligibility is preserved. Uppercase .PY
files are recognized but unsupported.

The default registry and its capability specifications
are immutable.

An explicitly supplied registry may substitute an
analyzer for an existing recognized language without
modifying the default registry.

Arbitrary third-party language registration and extension
discovery are not currently supported.

## Analyzer execution contract

An AnalyzerSpec supplies:

- parse(path): produce a source representation.
- prepare(root, trees): construct project-level context
  from successfully parsed sources of that language.
- analyze(tree, path, context): produce findings.
- rule_ids: identifiers for the available analyzer rules.
- limitations: descriptions of the analyzer's scope.

The scanner groups successfully parsed source
representations by language.

Project-level context is prepared separately for each
language before its analysis stage.

The existing Python analyzer retains its project import
resolution and contextual remediation behavior.

Expected parsing, context preparation, and analysis
errors are recorded as scan errors.

A context preparation failure affects the corresponding
language group without preventing successful analysis
of other language groups.

Unexpected programming exceptions are not intentionally
suppressed by the expected-error handling contract.

Source size limits are enforced before parsing.

## Coverage accounting

Aggregate coverage is independent of the legacy Python
file counters.

For the recognized candidate population:

    candidate = analyzed + unsupported + failed

The same reconciliation applies to each language.

Legacy files_discovered and files_analyzed retain their
established Python-specific meanings.

Coverage status describes execution of available checks,
not comprehensive accessibility compliance.

Existing discovery exclusions and Git-aware discovery
remain in effect.

## Execution-derived reporting

Active rules are derived from analyzers that successfully
complete analysis for at least one source.

A successful analyzer can report active rules even when
it produces no findings.

A failed parse, failed context preparation, or failed
analysis does not independently establish active rules.

The active-rule list describes successful analyzer
execution, not proof that every possible rule condition
was evaluated for every source.

Analyzer-specific limitations are included only for
analyzers that successfully complete analysis.

Generic accessibility and coverage limitations remain
applicable to all reports.

Finding filters preserve scan coverage and active-rule
metadata.

JSON, text, Markdown, and SARIF report aggregate coverage
and execution-derived rule information.

JSON retains rules_implemented as a legacy compatibility
field. It is not a per-scan success indicator.

SARIF declares active rules even when they produce no
findings. Rules associated with reported findings are
also declared.

SARIF invocation success reflects scan execution errors,
not accessibility certification or complete coverage.

## Qualification

The architecture has been exercised using the existing
Python analyzer and a synthetic second analyzer.

Qualification includes:

- Immutable default registry.
- Mixed-language dispatch.
- Three-stage execution ordering.
- Independent aggregate and legacy counters.
- Parse, context, and analysis failure isolation.
- Resource-limit enforcement.
- Execution-derived reporting.
- Finding-filter metadata preservation.
- Existing regression and frozen benchmark preservation.

The synthetic analyzer is qualification infrastructure,
not an implementation of HTML accessibility analysis.

## Remaining limitations

Formal SARIF schema validation remains pending.

Existing discovery edge cases involving filesystem
traversal errors, special files, and Git probe failures
require further qualification.

The registry does not provide dynamic plugin discovery
or a stable third-party extension interface.

Static analysis cannot establish complete accessibility
compliance. Runtime verification and manual assistive
technology testing remain necessary.

## S11-A6 HTML analyzer integration

The language registry now activates native HTML analysis
for supported `.html` and `.htm` sources.

The existing three-stage parse, prepare and analyze
contract remains in place.

HTML parsing uses a bounded source representation
rather than a browser DOM. Associations remain local
to each document.

The extended analyzer result contract returns findings
and review observations separately. Existing analyzers
returning finding lists remain supported.

The scanner preserves deterministic source ordering,
legacy Python counters, aggregate language coverage
and execution-derived rule metadata.

HTML observations survive finding filters and remain
separate from findings in all four report formats.

Strict coverage rejects indeterminate observations
without changing their classification into findings.

The existing Python correction workflow is unchanged.
HTML automatic corrections remain unavailable.

See [HTML naming analysis](html-naming.md) for the
supported semantics, limitations and qualification scope.
