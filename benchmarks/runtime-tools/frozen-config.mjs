/** Validate the supervised scenario contract before a browser can be opened. */
export function assertHeadedBinary(binary) {
  if (binary && /headless[_-]shell/i.test(binary)) {
    throw new Error('The supervised app runner needs a visible browser. Use installed Chrome or headed Playwright WebKit.');
  }
}

export const frozenRevision = '86fb20825155265411f8314bc85cdf2cf0ad9f10';
export const frozenSha256 = 'e56049273cbb9c8364375528e1c771f57cda928d45bd667f546008ce5db5a3b8';
export const scenarioIds = [
  'block-reset', 'deletion-cancel', 'deletion-confirm', 'override-cancel', 'override-confirm',
];

const acceptedIsolation = [
  'disposableData', 'offlineExceptLoopback', 'noInstallers', 'sharingDisabled',
];

function concrete(value) {
  return typeof value === 'string' && value.trim() && !value.includes('REPLACE_ME');
}

export function validateConfig(config) {
  const url = new URL(config.url);
  if (url.protocol !== 'http:' || url.hostname !== '127.0.0.1' || !url.port
      || url.username || url.password || url.search || url.hash) {
    throw new Error('Use an explicit http://127.0.0.1:PORT app URL without credentials or query data.');
  }
  if (!Number.isSafeInteger(config.listenerPid) || config.listenerPid < 1 || !concrete(config.checkout)) {
    throw new Error('Provide the frozen checkout and the supervised app listener PID.');
  }
  if (!acceptedIsolation.every(item => config.isolation?.[item] === true)) {
    throw new Error('Explicitly confirm the four isolation prerequisites before launch.');
  }
  for (const id of scenarioIds) {
    const test = config.cases?.[id];
    for (const key of ['setup', 'trigger', 'keyboardStart', 'scope', 'afterScope']) {
      if (!concrete(test?.[key])) throw new Error(`${id}: complete ${key}.`);
    }
    const required = id === 'block-reset' ? ['target', 'neighbor'] : ['target', 'neighbor', 'dialog'];
    if (id !== 'block-reset' && !concrete(test.returnFocus)) {
      throw new Error(`${id}: provide the expected focus-return selector.`);
    }
    for (const key of required) {
      const check = test.checks?.[key];
      const supported = check && ['text', 'value', 'present', 'visible'].includes(check.kind);
      const type = check && ['text', 'value'].includes(check.kind) ? 'string' : 'boolean';
      if (!supported || !concrete(check.selector) || typeof check.before !== type || typeof check.after !== type
          || (type === 'string' && [check.before, check.after].some(value => value.includes('REPLACE_ME')))) {
        throw new Error(`${id}: provide a concrete before/after check for ${key}.`);
      }
    }
    const { target, neighbor, dialog } = test.checks;
    if (neighbor.before !== neighbor.after || neighbor.before === false) {
      throw new Error(`${id}: require an existing neighbor to remain unchanged.`);
    }
    const cancels = id.endsWith('cancel');
    if ((target.before === target.after) !== cancels || (cancels && target.before === false)) {
      throw new Error(`${id}: require preservation on cancel and a changed target for reset or confirmation.`);
    }
    if (id.startsWith('deletion') && (target.kind !== 'present' || target.before !== true)) {
      throw new Error(`${id}: verify presence of the disposable deletion target before activation.`);
    }
    if (id === 'block-reset' && target.kind !== 'value') throw new Error('Verify reset through the block value.');
    if (dialog && (dialog.kind !== 'visible' || dialog.before !== true || dialog.after !== false)) {
      throw new Error(`${id}: require the dialog to be visible before and closed after activation.`);
    }
  }
  return url;
}

export function assertListener(listenerOutput, port) {
  const listeners = listenerOutput.split('\n').filter(line => line.startsWith('n'));
  if (listeners.length !== 1 || listeners[0] !== `n127.0.0.1:${port}`) {
    throw new Error('The supplied app PID must listen on exactly the configured IPv4 loopback endpoint.');
  }
}
