import assert from 'node:assert/strict';
import test from 'node:test';
import { browserLaunch } from './browser.mjs';

const chromium = { name: 'chromium' };
const webkit = { name: 'webkit' };
const browsers = { chromium, webkit };

test('Chromium retains its sandbox on either executable path', () => {
  for (const binary of [undefined, './headless-shell']) {
    const result = browserLaunch('chromium', binary, browsers);
    assert.equal(result.browserType, chromium);
    assert.equal(result.options.chromiumSandbox, true);
    assert.equal(result.options.args, undefined);
  }
});

test('WebKit uses its pinned Playwright binary and adds no launch flags', () => {
  assert.deepEqual(browserLaunch('webkit', undefined, browsers), { browserType: webkit, options: {} });
  assert.throws(() => browserLaunch('webkit', './Safari', browsers), /pinned Playwright WebKit/);
});

test('unsupported engine names do not fall through to Chromium', () => {
  assert.throws(() => browserLaunch('safari', undefined, browsers), /must be chromium or webkit/);
});
