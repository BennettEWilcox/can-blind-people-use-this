# Third-party dependency and license register

This register distinguishes shipped dependencies from optional candidates.
Package and license review must precede new adoption or redistribution.

| Component | Scope | Version or status | License |
| --- | --- | --- | --- |
| tree-sitter | Existing CBPUT runtime dependency | 0.27.0 | MIT license confirmed in the locally installed artifact |
| tree-sitter-javascript | Existing CBPUT runtime dependency | 0.25.0 | MIT license confirmed in the locally installed artifact |
| tree-sitter-html | CBPUT runtime dependency for bounded native HTML source analysis | 0.23.2 | MIT; packaged license verified against versioned upstream source |
| Playwright and browser tooling | Optional independent runtime validation | Playwright 1.65.2 with playwright-core 1.65.2 | Apache-2.0, retain both LICENSE and NOTICE when redistributing |
| axe-core | Optional independent runtime validation | 4.14.0 | MPL-2.0, retain notices and preserve covered source availability if redistributing |

Record exact distributions, transitive dependencies, notices, and any
redistribution obligations before adoption. The runtime investigation leaves these tools optional. See
[third-party notices](../THIRD_PARTY_NOTICES.md) for the v0.2 distribution scope.

- [Playwright license](https://github.com/microsoft/playwright/blob/main/LICENSE)
- [axe-core repository and license](https://github.com/dequelabs/axe-core)

The reviewed lockfile resolves exactly three development packages:
Playwright 1.65.2, playwright-core 1.65.2, and axe-core 4.14.0. A local
installation used Node 26.14.0, npm 11.21.3, and skipped lifecycle scripts
and optional packages. npm reported zero known vulnerabilities in the
resolved graph at review time. CBPUT does not bundle or redistribute
these packages.

Browser candidates tested for launch were installed Google Chrome
158.0.8127.109 and the official macOS arm64 Chrome for Testing Headless
Shell 159.0.8154.59. The latter archive's SHA-256 was
ecc6d4de24a3b0319fd1c6b7c284d05c6798ce4649c4b74a7d657fd6ad1b4c3b.
The browser signature was verified, and the bundled LICENSE.headless_shell
contains Chromium and third-party notices. Retain those notices if
redistribution is ever considered and review applicable browser terms
separately. The Chrome archives and installed binaries are untracked
scratch inputs. FFmpeg was neither required nor downloaded.
[Chrome for Testing availability](https://googlechromelabs.github.io/chrome-for-testing/)

Native Safari 27.2 and its bundled SafariDriver are system tools. No
additional WebDriver client was installed. Optional Playwright WebKit is
pinned to the browser manifest for Playwright 1.65.2 (build 2388 on
macOS 26 arm64). The official archive was provisioned only in an isolated
scratch cache for local testing. Its Playwright.app and key XPC components
passed signature verification. WebKit upstream includes LGPL- and
BSD-licensed code. The archive includes notices for bundled components;
retain them and review the applicable obligations before any redistribution.
The separate FFmpeg component was not fetched. The archive and extracted
binaries are outside the CBPUT source and distributions.
[WebKit licensing](https://webkit.org/licensing-webkit/)

For the local distribution check, uv 0.13.13 used the previously cached
setuptools 84.2.1 backend in an offline scratch build. The built wheel's
metadata at that checkpoint retained MIT and only the two existing pinned Tree-sitter
runtime dependencies. The source archive included the optional Node
harness sources and lockfiles. Neither archive contained installed Node
packages or browser binaries. License notices for separately distributed
third-party binaries would need their own review.


## HTML grammar qualification

Tree-sitter HTML 0.23.2 was qualified with
Tree-sitter 0.27.0 and Tree-sitter JavaScript 0.25.0
on macOS ARM64 using Python 3.12.16.

Upstream:
https://github.com/tree-sitter/tree-sitter-html

Versioned upstream commit:
5a5ca8551a179998360b4a4ca2c0f366a35acc03

Qualified macOS ARM64 wheel SHA-256:
3d0a83dd6cd1c7d4bcf6287b5145c92140f0194f8516f329ae8b9e952fbfa8ff

The packaged MIT license matches the upstream
license. Copyright (c) 2014 Max Brunsfeld.

The grammar is separately installed, not vendored.
Published wheel availability on other platforms
does not establish runtime qualification.

Source syntax analysis is not equivalent to browser
DOM analysis or computed accessible-name validation.
