/** Run the five frozen runtime cases from a supervised interactive Terminal. */
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readFile, realpath, open } from 'node:fs/promises';
import { resolve } from 'node:path';
import { createInterface } from 'node:readline/promises';
import { createRequire } from 'node:module';

import { browserLaunch } from './browser.mjs';
import { assertHeadedBinary, assertListener, frozenRevision, frozenSha256, scenarioIds, validateConfig } from './frozen-config.mjs';

const [toolchain, recipe, output, binary] = process.argv.slice(2);
if (!toolchain || !recipe || !output || !process.stdin.isTTY || !process.stdout.isTTY) {
  throw new Error('Usage (supervised Terminal only): node frozen.mjs TOOLCHAIN RECIPE NEW-REPORT.json [HEADED-CHROMIUM-BINARY]');
}
assertHeadedBinary(binary);
const config = JSON.parse(await readFile(recipe, 'utf8'));
const url = validateConfig(config);
const checkout = await realpath(config.checkout);
const git = (...args) => execFileSync('/usr/bin/git', ['-C', checkout, ...args], {
  encoding: 'utf8', timeout: 5000, env: { ...process.env, GIT_OPTIONAL_LOCKS: '0' },
}).trim();

async function verifyApp() {
  assert.equal(git('rev-parse', '--show-toplevel'), checkout, 'Supply the checkout root.');
  assert.equal(git('rev-parse', 'HEAD'), frozenRevision, 'Unexpected checkout revision.');
  assert.equal(git('status', '--porcelain', '--untracked-files=no'), '', 'Tracked application source changed.');
  const checksum = createHash('sha256').update(await readFile(resolve(checkout, 'lib/gradio.py'))).digest('hex');
  assert.equal(checksum, frozenSha256, 'Frozen Gradio source changed.');
  const cwd = execFileSync('/usr/sbin/lsof', ['-nP', '-a', '-p', String(config.listenerPid),
    '-d', 'cwd', '-Fn'], { encoding: 'utf8', timeout: 5000 });
  assert.ok(cwd.split('\n').includes(`n${checkout}`), 'App PID is not running from the frozen checkout.');
  const listener = execFileSync('/usr/sbin/lsof', ['-nP', '-a', '-p', String(config.listenerPid),
    '-iTCP', '-sTCP:LISTEN', '-Fn'], { encoding: 'utf8', timeout: 5000 });
  assertListener(listener, url.port);
}

const require = createRequire(resolve(toolchain, 'package.json'));
const engine = process.env.CBPUT_RUNTIME_BROWSER ?? 'chromium';
const { browserType, options } = browserLaunch(engine, binary, require('playwright'));
const axe = require('axe-core');
await verifyApp();
const reportFile = await open(output, 'wx', 0o600);
const prompt = createInterface({ input: process.stdin, output: process.stdout });
const report = { scope: 'frozen app supervised runtime', revision: frozenRevision,
  sourceSha256: frozenSha256, engine, playwright: require('playwright/package.json').version,
  axeCore: axe.version, startedAt: new Date().toISOString(), manualVoiceOver: 'pending',
  cases: [], status: 'incomplete' };
let browser;

async function observe(page, check) {
  const locator = page.locator(check.selector);
  const count = await locator.count();
  assert.ok(count <= 1, `Ambiguous fixture selector: ${check.selector}`);
  if (check.kind === 'present') return count === 1;
  if (check.kind === 'visible') return count === 1 && locator.isVisible();
  assert.equal(count, 1, `Fixture target absent: ${check.selector}`);
  return check.kind === 'value' ? locator.inputValue() : (await locator.textContent()).trim();
}

async function state(page, checks, phase) {
  const observed = {};
  for (const [key, check] of Object.entries(checks)) {
    observed[key] = await observe(page, check);
    if (phase) assert.equal(observed[key], check[phase], `${key} fixture state did not match ${phase}.`);
  }
  return observed;
}

async function scan(page, selector) {
  await page.evaluate(axe.source);
  return page.evaluate(async scope => {
    const result = await globalThis.axe.run(scope);
    return {
      violations: result.violations.map(({ id, impact, nodes }) => ({ id, impact, targets: nodes.map(node => node.target) })),
      incomplete: result.incomplete.map(({ id }) => id),
    };
  }, selector);
}

async function runCase(entry) {
  const spec = config.cases[entry.id];
  const context = await browser.newContext({ serviceWorkers: 'block' });
  try {
    await context.route('**/*', route =>
      new URL(route.request().url()).origin === url.origin ? route.continue() : route.abort());
    await context.routeWebSocket('**/*', socket =>
      new URL(socket.url()).host === url.host && new URL(socket.url()).protocol === 'ws:'
        ? socket.connectToServer() : socket.close());
    const page = await context.newPage();
    page.setDefaultTimeout(5000);
    await page.goto(url.href);
    await page.bringToFront();
    const answer = await prompt.question(`\n${entry.id}: ${spec.setup}\nType ready to verify the fixture, or skip: `);
    if (answer.trim() !== 'ready') {
      entry.state = 'skipped';
      return;
    }
    await verifyApp();
    const trigger = page.locator(spec.trigger);
    assert.equal(await trigger.count(), 1, 'The rendered trigger is ambiguous.');
    assert.equal(await trigger.isVisible(), true, 'The selected trigger is not rendered.');
    entry.before = await state(page, spec.checks, 'before');
    entry.ariaBefore = await page.locator(spec.scope).ariaSnapshot();
    entry.axeBefore = await scan(page, spec.scope);
    const start = page.locator(spec.keyboardStart);
    assert.equal(await start.count(), 1, 'The keyboard starting point is ambiguous.');
    await start.focus();
    assert.equal(await start.evaluate(node => node === document.activeElement), true,
      'Keyboard starting point did not receive focus.');
    entry.tabSequence = [];
    let reached = false;
    for (let step = 0; step < 12 && !reached; step++) {
      await page.keyboard.press('Tab');
      entry.tabSequence.push(await page.evaluate(() => ({
        id: document.activeElement?.id || '',
        tag: document.activeElement?.tagName || '',
      })));
      reached = await trigger.evaluate(node => node === document.activeElement);
    }
    entry.keyboardReachability = reached ? 'observed' : 'not reached in twelve tabs';
    const activation = await prompt.question(`Fixture verified. Type activate ${entry.id} to test this disposable action: `);
    if (activation.trim() !== `activate ${entry.id}`) {
      entry.state = 'skipped';
      return;
    }
    await verifyApp();
    await state(page, spec.checks, 'before');
    if (reached) {
      assert.equal(await trigger.evaluate(node => node === document.activeElement), true, 'Trigger focus changed.');
      await page.keyboard.press('Enter');
      entry.activation = 'keyboard';
    } else {
      await trigger.click();
      entry.activation = 'pointer only';
    }
    // Backend updates can be asynchronous; poll without reactivating the control.
    const end = Date.now() + 10000;
    do {
      entry.after = await state(page, spec.checks);
      if (Object.keys(spec.checks).every(key => entry.after[key] === spec.checks[key].after)) break;
      await new Promise(resolve => setTimeout(resolve, 150));
    } while (Date.now() < end);
    for (const [key, check] of Object.entries(spec.checks)) {
      assert.equal(entry.after[key], check.after, `${key} fixture state did not match after activation.`);
    }
    entry.behavior = 'observed';
    if (spec.returnFocus) {
      const expected = page.locator(spec.returnFocus);
      entry.focusReturned = await expected.count() === 1
        && await expected.evaluate(node => node === document.activeElement);
    }
    entry.ariaAfter = await page.locator(spec.afterScope).ariaSnapshot();
    entry.axeAfter = await scan(page, spec.afterScope);
    entry.state = 'captured';
  } finally {
    await context.close();
  }
}

try {
  browser = await browserType.launch({ ...options, headless: false, timeout: 15000 });
  report.browser = browser.version();
  for (const id of scenarioIds) {
    const entry = { id, state: 'incomplete' };
    report.cases.push(entry);
    try {
      await runCase(entry);
    } catch (error) {
      entry.error = String(error).split('\n')[0];
      // Preserve evidence, but do not activate another control after a failed assertion.
      break;
    }
  }
  if (report.cases.length === scenarioIds.length && report.cases.every(entry => entry.state === 'captured')) {
    report.status = 'captured; independent review required';
  } else {
    process.exitCode = 1;
  }
} catch (error) {
  report.error = String(error).split('\n')[0];
  process.exitCode = 1;
} finally {
  prompt.close();
  try {
    await browser?.close();
  } finally {
    await reportFile.writeFile(JSON.stringify(report, null, 2) + '\n');
    await reportFile.close();
    console.log(`Private runtime report: ${output}`);
  }
}
