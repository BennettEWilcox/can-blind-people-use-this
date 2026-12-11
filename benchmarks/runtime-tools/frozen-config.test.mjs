import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import { assertHeadedBinary, assertListener, scenarioIds, validateConfig } from './frozen-config.mjs';

const example = JSON.parse(await readFile(new URL('./frozen.example.json', import.meta.url), 'utf8'));
function recipe() {
  const config = JSON.parse(JSON.stringify(example).replace(/REPLACE_ME_[\w-]+/g, 'fixture'));
  config.listenerPid = 1234;
  for (const key of Object.keys(config.isolation)) config.isolation[key] = true;
  config.cases['override-confirm'].checks.target.after = 'changed';
  return config;
}

test('requires all five completed fixtures and explicit isolation confirmation', () => {
  assert.equal(validateConfig(recipe()).origin, 'http://127.0.0.1:7860');
  assert.equal(Object.keys(example.cases).length, scenarioIds.length);
  const incomplete = recipe();
  delete incomplete.cases['override-confirm'];
  assert.throws(() => validateConfig(incomplete), /override-confirm/);
  assert.throws(() => validateConfig(example), /checkout/);
  const rejected = recipe();
  rejected.isolation.noInstallers = false;
  assert.throws(() => validateConfig(rejected), /isolation/);
});

test('rejects network endpoints, implicit ports, credentials, and query data', () => {
  for (const url of ['https://example.org:7860', 'http://localhost:7860', 'http://127.0.0.1',
    'http://user@127.0.0.1:7860', 'http://127.0.0.1:7860/?token=x']) {
    assert.throws(() => validateConfig({ ...recipe(), url }), /127\.0\.0\.1/);
  }
});

test('cannot mark a cancellation as changed or a confirmation as preserved', () => {
  const cancel = recipe();
  cancel.cases['deletion-cancel'].checks.target.after = false;
  assert.throws(() => validateConfig(cancel), /preservation on cancel/);
  const confirm = recipe();
  confirm.cases['override-confirm'].checks.target.after = 'fixture';
  assert.throws(() => validateConfig(confirm), /changed target/);
  const malformed = recipe();
  malformed.cases['deletion-confirm'].checks.dialog.kind = 'present';
  assert.throws(() => validateConfig(malformed), /visible before and closed after/);
});

test('only the exact IPv4 loopback listener is accepted', () => {
  assert.doesNotThrow(() => assertListener('p123\nf4\nn127.0.0.1:7860\n', '7860'));
  for (const listeners of ['n*:7860', 'n[::1]:7860', 'n127.0.0.1:7861',
    'n127.0.0.1:7860\nn*:7861']) {
    assert.throws(() => assertListener(listeners, '7860'), /exactly the configured/);
  }
});


test('supervised app runs reject a headless-only binary', () => {
  assert.throws(() => assertHeadedBinary('/cache/chrome-headless-shell'), /visible browser/);
  assert.doesNotThrow(() => assertHeadedBinary('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'));
  assert.doesNotThrow(() => assertHeadedBinary(undefined));
});
