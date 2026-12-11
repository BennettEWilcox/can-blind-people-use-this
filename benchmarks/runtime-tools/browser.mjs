/** Choose an approved browser path without changing its security settings. */
import { resolve } from 'node:path';

export function browserLaunch(engine, browserBinary, { chromium, webkit }) {
  if (engine === 'webkit') {
    if (browserBinary) throw new Error('Use the pinned Playwright WebKit build in PLAYWRIGHT_BROWSERS_PATH.');
    return { browserType: webkit, options: {} };
  }
  if (engine !== 'chromium') throw new Error('CBPUT_RUNTIME_BROWSER must be chromium or webkit.');
  return {
    browserType: chromium,
    options: {
      ...(browserBinary ? { executablePath: resolve(browserBinary) } : { channel: 'chrome' }),
      chromiumSandbox: true,
    },
  };
}
