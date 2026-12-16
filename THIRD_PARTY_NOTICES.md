# CBPUT v0.2.0 notices

The CBPUT v0.2.0 distribution contains CBPUT Core and is licensed under
AGPL-3.0-only. See [LICENSE](LICENSE). The alternative licensing notice
in the README applies only to the planned CBPUT Spatial component.
Existing MIT grants for earlier revisions and releases remain in effect.
The original copyright and permission notice is in
[MIT-legacy.txt](LICENSES/MIT-legacy.txt).

## Separately installed runtime dependencies

- **Tree-sitter 0.27.0**. MIT. Copyright (c) 2019 Max Brunsfeld, GitHub.
  The separately distributed dependency carries its license text.
- **Tree-sitter JavaScript 0.25.0**. MIT. Copyright (c) 2014 Max Brunsfeld.
  The separately distributed dependency carries its license text.

- **Tree-sitter HTML 0.23.2**. MIT. Copyright (c) 2014 Max Brunsfeld.
  The separately distributed dependency carries its license text.

## Optional development tooling

The optional runtime-validation lockfile references Playwright and
playwright-core 1.65.2 (Apache-2.0) and axe-core 4.14.0 (MPL-2.0).
They are separately installed and remain subject to their original
licenses. CBPUT's source distribution includes the harness and its
lockfile. CBPUT distributions exclude installed Node packages, browser
binaries, external application snapshots, and their test assets.

See the [dependency register](docs/third-party-dependencies.md) for the
scope and upstream references. A separate agreement for CBPUT cannot
waive the licenses of independently distributed material.
