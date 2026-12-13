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
At this initial checkpoint, rendered semantics, behavior, and automated scans had not run.
At this initial checkpoint, manual screen reader checks remained pending for all five controls.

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

## Browser diagnosis and supervised Mac mini run

The signed Headless Shell also aborted when invoked directly on a network-free
data URL, outside Playwright but inside the same Codex execution environment.
The direct process returned 133 without rendering. Chromium reported
`bootstrap_check_in ... MachPortRendezvousServer: Permission denied (1100)`.
This isolates the failure to browser startup or the host execution boundary.
A supervised Mac desktop probe of the same preserved Headless Shell build
passed on December 10, 2026 at about 7:28 p.m. Eastern. Playwright 1.65.2
rendered the offline document in Chromium 159.0.8154.59, and both browser
and probe exited 0 with the Chromium sandbox enabled. That comparison
supports a Codex execution boundary explanation for the Chromium failure.
It does not isolate the exact permission or explain WebKit's separate
abort. The original desktop diagnostics are preserved outside Git.

From the Mac mini desktop, use the pinned scratch toolchain to run:

    node benchmarks/runtime-tools/probe.mjs /path/to/toolchain /path/to/chrome-headless-shell

Keep the Chromium sandbox enabled. The probe must pass before running the
surrogate. The probe and surrogate do not require an app or network service.
For the frozen app run, record and verify these prerequisites:

1. Use a disposable checkout at the frozen after revision with an exact
   lib/gradio.py checksum match. Use a separate macOS account or equivalent
   filesystem containment if app configuration cannot guarantee that all
   writable paths point into disposable storage. Do not share live sessions,
   model caches, credentials, or generated audiobook directories.
2. Prepare a separate Python environment before launching. Record an exact
   package inventory and how it was provisioned. Review the launch entry point
   so it does not invoke device, Python, model, or voice installers. Keep
   outbound network blocked for the app and browser except browser access to
   the loopback test service. If a preflight dependency is missing, stop and
   document it. Preserve the frozen gradio.py and document any launcher-only
   adaptation separately.
3. Bind the service explicitly to 127.0.0.1 on an unused port with sharing
   disabled. Verify the actual listener address and process before opening
   the browser. The stock launcher does not meet this requirement as-is.
4. Seed separate disposable targets and neighbors for reset, deletion and
   override. Start each case from a known state. Confirm which node is
   keyboard reachable, which node appears in the accessibility snapshot, and
   which activation reaches the behavior. Keep scoped axe-core results
   separate from the before-and-after state assertions.
5. In a later approved screen reader session, record VoiceOver announcements,
   keyboard activation, focus return, and any divergence from browser evidence.
   Mark unperformed or inconclusive checks explicitly and retain the exact
   browser, app revision, fixture setup and state for reproduction.

Do not grant broad execution access or remove browser security flags to
make a test pass. Applicable browser and functional checks remain v0.2.0
release requirements. The [targeted VoiceOver diagnostic](frozen-accessibility-triage.md)
records observations for five controls. Comprehensive manual VoiceOver
and automated screen reader validation remain deferred, including
Guidepup installation and configuration.

## Safari and Playwright WebKit alternatives

Native Safari and SafariDriver 27.2 (21625.2.8.18.4) were detected on
macOS 26.7.3 arm64. SafariDriver is a separate native-browser path,
particularly useful alongside a later Safari/VoiceOver session. Apple
requires scoped WebDriver enablement and uses isolated automation windows.
No Safari configuration was changed and no WebDriver session was created.
On the supervised desktop, confirm that Safari automation is authorized,
verify its local listener and use a disposable automation window. Use
the same loopback-only app and disposable fixtures as for Chromium.
Record browser semantics, WebDriver behavior, and VoiceOver experience
as separate observations.
[Apple Safari WebDriver](https://developer.apple.com/documentation/safari-developer-tools/webdriver/)
· [Enablement](https://developer.apple.com/documentation/safari-developer-tools/macos-enabling-webdriver)

Playwright 1.65.2 pins WebKit 27.2 build 2388 for this platform. The
official macOS arm64 archive was installed separately from CBPUT.
Playwright WebKit is a patched browser build that can
reuse the Playwright probe and surrogate; successful WebKit evidence does
not establish native Safari or VoiceOver behavior.
[Playwright browser support](https://playwright.dev/docs/browsers#webkit)

Use a reviewed, isolated browser cache with the matching build. Run the
offline probe before any app access:

    CBPUT_RUNTIME_BROWSER=webkit PLAYWRIGHT_BROWSERS_PATH=/path/to/cache node benchmarks/runtime-tools/probe.mjs /path/to/toolchain

Run the surrogate with the same environment variables and replace
`probe.mjs` with `surrogate.mjs`. The runners leave security defaults
intact. Use the strict suite and both original frozen benchmarks for
source verification independently of browser availability.

### Pinned WebKit launch attempt

The [pinned WebKit 2388 archive](https://cdn.playwright.dev/dbazure/download/playwright/builds/webkit/2388/webkit-mac-26-arm64.zip)
was fetched over HTTPS. Its observed SHA-256 was
d3cc730027105a014d0cbf53925bd7eababbdf8dbccbb4a3a1713c5f631dbcaf.
The archive was extracted as `webkit-2388` under the isolated
`PLAYWRIGHT_BROWSERS_PATH`. Preserve the package's included notices and
repeat signature verification on Playwright.app and the Networking,
WebContent, and GPU XPC components before using it. No FFmpeg binary was
downloaded.

The offline Playwright probe could resolve and start the WebKit launcher,
but the bundled Playwright process aborted before creating a context.
The debug log reported Abort trap 6 and launcher exit code 134. This
establishes a startup blocker in the current environment. It does not
establish that the WebKit abort had the same cause as Chromium's explicit
Mach-port denial. No surrogate page, axe-core scan, or frozen control was
exercised through WebKit. Repeat the offline probe under the supervised
desktop account before attempting the contained app run. Native Safari
automation settings and VoiceOver testing remain deferred.

## Supervised troubleshooting quick procedure

Further browser launches are paused after macOS displayed unexpected-quit
notifications. The approved toolchain, browser archives, extracted builds,
and original diagnostic logs are preserved outside Git. Start only when a
desktop supervisor is available.

1. Recheck tool versions, archive hashes and browser signatures against the
   [dependency register](third-party-dependencies.md). Use a dedicated test
   account or isolated desktop and disposable app data. Keep browser and
   OS protections enabled.
2. From the Mac desktop login session, run the offline probe once with a
   pinned browser. It starts no app, serves no network content and uses a
   fresh browser context. If it quits, stop that path and retain the timestamp,
   exit, and browser crash report. Do not retry repeatedly.
3. Use the recorded Chromium desktop pass and Codex-side Mach bootstrap
   denial as the initial comparison. Do not repeat the Codex launch unless
   a supervised investigation needs more evidence. Keep WebKit's abort
   separate unless its crash report establishes a common cause. Do not
   expand sandbox permissions to force a launch.
4. For native Safari, have the supervisor review and explicitly enable only
   Safari WebDriver automation in the dedicated test account if needed.
   Verify SafariDriver listens only on loopback, use its isolated automation
   window, and restore the prior automation setting when done. First use an
   offline probe. Do not disable local file restrictions, cross-origin
   restrictions, or other Safari security settings.
5. After an offline probe passes, run the disposable surrogate, then the
   isolated, checksum-matched app under the requirements above. Record
   browser, axe-core, and behavioral results separately. Retain the manual
   VoiceOver procedure for later approved work. If the frozen app or a
   control cannot be exercised safely, mark that check pending.

Applicable runtime browser and functional verification remain v0.2.0
release requirements. A browser configuration test, launch probe, or
surrogate result does not satisfy the frozen app checks. Screen reader
observations, when collected later, are a separate evidence record.

## Supervised frozen-app runner

The runner attaches to a separately prepared app. It never starts the
stock launcher or installs packages. Before creating a browser context
and before activating a control, it checks the frozen revision and file
hash, clean tracked source, the listener PID's checkout working directory,
and its exclusive TCP listener on the configured IPv4 loopback port.
It blocks non-origin requests and WebSocket connections in the browser
context. App process egress containment and disposable storage must
already be verified by the supervisor.

Copy `benchmarks/runtime-tools/frozen.example.json` to private scratch
storage. Complete all five fixture recipes from the disposable app, using
unique selectors for the actual rendered triggers and a focusable start
point for keyboard traversal. Set the checkout, loopback URL and actual
listener PID and attest to containment only after verifying it. For the
modals, record an expected focus-return target and an observable state or
item representing the effect. Fixture expectations must distinguish
unchanged cancel cases from changed confirm cases and preserve a neighbor.
Keep recipe text free of personal data and credentials.

From a supervised Mac desktop Terminal, using the preserved toolchain and
installed desktop Chrome:

    node benchmarks/runtime-tools/frozen.mjs /path/to/toolchain /path/to/recipe.json /path/to/new-runtime-report.json

The supervised suite requires a visible browser window for fixture setup.
Headless Shell is for the offline probe only. Record the actual desktop
browser version in the result. The runner also accepts a headed Chromium
executable as its fourth argument. Keep browser security enabled.

The runner uses a visible browser so the operator can set up each case in
a fresh context. Each case first asks for readiness, verifies preconditions,
captures ARIA and scoped axe-core observations, and checks keyboard focus
through up to twelve Tab presses. It requires a second, case-specific
confirmation before a single activation. If keyboard reachability was not
observed, it exercises the configured rendered trigger by pointer and
records that limitation. It checks the before and after fixture state,
focus return for dialogs, and before and after accessibility evidence.

The report is private and written to a new file only. It preserves partial
results and stops after a failed assertion. Review the report for actual
behavior and accessibility failures; a captured case is not a conformance
claim. VoiceOver observations must be collected separately. Configuration
tests and JavaScript syntax checks passed locally. This full runner has not
yet been exercised against the frozen app.

## Subsequent validation checkpoint

December 12, 2026.

Supervised contained Chromium investigations subsequently
produced rendered and behavioral evidence for selected
ebook2audiobook controls.

A separate synthetic browser comparison established selected
accessible-name, keyboard activation, geometry, pointer,
and event-forwarding results.

These results supersede earlier statements that no rendered
investigations had occurred. Earlier sections remain as
historical records of the initial environment and blockers.

Generated real-application corrections, final candidate
runtime acceptance, and comprehensive screen reader
validation remain separate evidence requirements.

The independent P06-P09 CLI exercise established source
correction behavior only. It did not launch Gradio or
exercise a rendered interface.
