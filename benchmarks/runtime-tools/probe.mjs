/** Test a sandbox-enabled browser launch without starting a server. */
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import { browserLaunch } from './browser.mjs';

const [toolchain, browserBinary] = process.argv.slice(2);
if (!toolchain) throw new Error('Pass the isolated toolchain directory and optional browser binary.');
const require = createRequire(resolve(toolchain, 'package.json'));
const engine = process.env.CBPUT_RUNTIME_BROWSER ?? 'chromium';
const launch = browserLaunch(engine, browserBinary, require('playwright'));
const observations = { scope: 'offline launch probe only', engine, playwright: require('playwright/package.json').version };
let browser;
try {
  browser = await launch.browserType.launch({ ...launch.options, timeout: 15000 });
  const context = await browser.newContext({ serviceWorkers: 'block' });
  try {
    await context.route('**/*', route => route.abort());
    const page = await context.newPage();
    await page.setContent('<title>Local probe</title><main>Local probe</main>');
    if (await page.title() !== 'Local probe') throw new Error('Unexpected offline page result.');
    observations.result = 'passed';
    observations.browser = browser.version();
  } finally {
    await context.close();
  }
} catch (error) {
  const detail = String(error).split('\n');
  const sandboxDiagnostic = detail.find(line => /MachPortRendezvous.*Permission denied/.test(line));
  observations.result = 'blocked';
  observations.diagnostic = sandboxDiagnostic
    ? 'Chromium Mach-port bootstrap check-in was denied.'
    : detail[0];
  process.exitCode = 1;
} finally {
  await browser?.close();
  console.log(JSON.stringify(observations, null, 2));
}
