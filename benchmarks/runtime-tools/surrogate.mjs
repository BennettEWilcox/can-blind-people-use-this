/** Disposable DOM surrogate. Its results do not describe ebook2audiobook. */
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import { browserLaunch } from './browser.mjs';

const [toolchain, browserBinary] = process.argv.slice(2);
if (!toolchain) throw new Error('Pass the isolated toolchain directory and optional browser binary.');
const require = createRequire(resolve(toolchain, 'package.json'));
const engine = process.env.CBPUT_RUNTIME_BROWSER ?? 'chromium';
const launch = browserLaunch(engine, browserBinary, require('playwright'));
const axe = require('axe-core');
const markup = await readFile(new URL('./surrogate.html', import.meta.url), 'utf8');

async function scan(page, scope) {
  await page.evaluate(axe.source);
  return page.evaluate(async (selector) => {
    const result = await globalThis.axe.run(selector);
    return {
      engine: result.testEngine.version,
      violations: result.violations.map(({ id, impact, nodes }) => ({
        id, impact, targets: nodes.map(node => node.target),
      })),
      incomplete: result.incomplete.map(entry => entry.id),
    };
  }, scope);
}

const browser = await launch.browserType.launch(launch.options);

async function withFixture(check) {
  const context = await browser.newContext({ serviceWorkers: 'block' });
  try {
    await context.route('**/*', route => route.abort());
    const page = await context.newPage();
    await page.setContent(markup);
    return await check(page);
  } finally {
    await context.close();
  }
}

try {
  const reset = await withFixture(async page => {
    const block = page.getByRole('region', { name: 'Blocks' });
    await page.getByLabel('Adjacent block').focus();
    await page.keyboard.press('Tab');
    const button = block.getByRole('button', { name: 'Reset active block' });
    assert.equal(await button.evaluate(node => node === document.activeElement), true);
    const aria = await block.ariaSnapshot();
    await page.keyboard.press('Enter');
    assert.equal(await page.getByLabel('Active block').inputValue(), 'Original');
    assert.equal(await page.getByLabel('Adjacent block').inputValue(), 'Keep');
    return { aria, keyboardActivation: true, axe: await scan(page, '#blocks') };
  });
  const dialogs = [];
  for (const kind of ['delete', 'override']) {
    for (const action of ['cancel', 'confirm']) {
      dialogs.push(await withFixture(async page => {
        const opener = page.locator('#' + kind);
        await opener.focus();
        await page.keyboard.press('Enter');
        const dialog = page.getByRole('dialog');
        const aria = await dialog.ariaSnapshot();
        assert.equal(await page.locator('#' + action + '-proxy').isVisible(), false);
        const focus = [];
        for (let step = 0; step < 4; step++) {
          await page.keyboard.press('Tab');
          focus.push(await page.evaluate(() => document.activeElement.id || document.activeElement.tagName));
        }
        assert.ok(!focus.includes(action) && !focus.includes(action + '-proxy'));
        const axeReport = await scan(page, '#modal');
        await dialog.locator('#' + action).click();
        assert.equal(await dialog.isVisible(), false);
        assert.equal(await opener.evaluate(node => node === document.activeElement), true);
        assert.equal(await page.locator('#neighbor').textContent(), 'Neighbor item');
        const removed = (await page.locator('#target').count()) === 0;
        const operation = await page.locator('#operation').textContent();
        assert.equal(removed, kind === 'delete' && action === 'confirm');
        assert.equal(operation, kind === 'override' && action === 'confirm' ? 'Override accepted' : 'Pending operation');
        return { kind, action, aria, focus, removed, operation, axe: axeReport };
      }));
    }
  }
  console.log(JSON.stringify({ scope: 'synthetic surrogate only', engine, browser: browser.version(),
    playwright: require('playwright/package.json').version, axeCore: axe.version,
    reset, dialogs, manualScreenReader: 'pending' }, null, 2));
} finally {
  await browser.close();
}
