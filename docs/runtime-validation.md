# Independent runtime validation

## Frozen source identity

The after revision is 86fb20825155265411f8314bc85cdf2cf0ad9f10. Its
lib/gradio.py SHA-256 is
e56049273cbb9c8364375528e1c771f57cda928d45bd667f546008ce5db5a3b8.

From the CBPUT checkout, inspect a candidate application checkout and an
optional Node toolchain without importing or launching the app:

    PYTHONDONTWRITEBYTECODE=1 PYTHONWARNINGS=error .venv/bin/python -B -W error -m benchmarks.runtime_preflight /path/to/checkout --toolchain /path/to/toolchain

The preflight verifies source provenance and checks tracked changes,
untracked files, and package metadata. It exits 1 when prerequisites are
missing and 2 when inspection fails. A successful preflight still requires
independent verification of isolation, tool execution, and app behavior.
Ignored data can exist even in a clean Git checkout.

## Isolation and evidence

Use a separate checkout, loopback-only server, fresh browser context, and
disposable storage outside the working installation. Verify where the app
reads and writes data before exercising deletion or override. Do not point
the runtime at an existing audiobook library or session. Record the app
revision, checksum, tool and browser versions, and fixture setup.

Capture rendered role, name, state, keyboard focus, and activation before
testing behavior. Observe the user-facing trigger and any source proxy
separately. Use axe-core in the relevant states and retain its findings
separately from behavioral assertions and actual screen reader experience.

| Control | Required behavioral evidence |
| --- | --- |
| Block reset | The intended block restores its original text. Neighboring blocks retain their values. |
| Deletion cancel | The dialog closes, focus is observed, and selected and neighboring items are preserved. |
| Deletion confirm | Only the intended disposable item is removed and resulting focus is observed. |
| Override cancel | The dialog closes and the current operation or selection is preserved. |
| Override confirm | Only the intended disposable selection or operation changes. |

## Current status

The existing local ebook2audiobook checkout matches the frozen revision and
file checksum. It contains application data and is unsuitable for this
investigation as-is. The optional Node wrappers are now available in an isolated scratch directory.
Both sandbox-enabled browser launches terminated before a browser context
was created. The frozen app's stock launcher can install packages, can use
existing data, and binds to all interfaces by default. It was not run.
Rendered semantics, behavior, and automated scans have not run.
Manual screen reader checks are pending for all five controls.

## Optional surrogate runner

Copy only the package manifest and lockfile from
benchmarks/runtime-tools to an isolated scratch directory. In that
directory run:

    npm ci --ignore-scripts --omit=optional --no-fund

Use a separately provisioned browser whose version, origin, and notices
have been recorded. From the CBPUT checkout, run:

    node benchmarks/runtime-tools/surrogate.mjs /path/to/toolchain /path/to/chrome-headless-shell

The runner uses a new browser context per case, blocks network requests,
and leaves Chromium's sandbox enabled. It records Playwright accessibility
snapshots, keyboard focus, source-proxy forwarding from pointer activation,
separate scoped axe-core findings, and behavior in disposable in-memory
HTML. It does not use ebook2audiobook source, files, or a live service.
A future successful surrogate run will validate the harness and fixture
only. JavaScript syntax was checked locally; browser assertions and scans
are pending.
