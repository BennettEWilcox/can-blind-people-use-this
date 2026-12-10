# Third-party dependency and license register

This register distinguishes shipped dependencies from optional candidates.
Package and license review must precede new adoption or redistribution.

| Component | Scope | Version or status | License |
| --- | --- | --- | --- |
| tree-sitter | Existing CBPUT runtime dependency | 0.27.0 | MIT, verify against the distributed artifact during release review |
| tree-sitter-javascript | Existing CBPUT runtime dependency | 0.25.0 | MIT, verify against the distributed artifact during release review |
| Playwright and browser tooling | Optional independent runtime validation | Candidate, pending approval and a locked dependency review | Playwright Apache-2.0, browser and bundled notices require separate review |
| axe-core | Optional independent runtime validation | Candidate, pending approval and a locked dependency review | MPL-2.0 |

Record exact distributions, transitive dependencies, notices, and any
redistribution obligations before adoption. The runtime investigation does
not change CBPUT's MIT license or make these candidate tools mandatory.

- [Playwright license](https://github.com/microsoft/playwright/blob/main/LICENSE)
- [axe-core repository and license](https://github.com/dequelabs/axe-core)
