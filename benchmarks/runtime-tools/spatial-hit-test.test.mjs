import assert from 'node:assert/strict';
import test from 'node:test';

import { samplePointerReceivers } from './spatial-hit-test.mjs';

function fixture() {
  const view = { innerWidth: 200, innerHeight: 100 };
  view.top = view;
  const hits = new Map();
  const doc = {
    defaultView: view,
    elementFromPoint(x, y) {
      assert.ok(x >= 0 && x < 200 && y >= 0 && y < 100);
      return hits.get(x) ?? null;
    },
  };
  const child = { localName: 'span' };
  const target = {
    localName: 'button',
    ownerDocument: doc,
    isConnected: true,
    getRootNode: () => doc,
    getClientRects: () => [{ x: 10, y: 10, width: 40, height: 24 }],
    contains: node => node === child,
  };
  hits.set(20, target);
  hits.set(21, child);
  hits.set(22, { localName: 'button' });
  return { doc, view, target, child, hits };
}

const point = (label, x, y = 20) => ({ label, x, y });

test('records raw rectangles and differentiates target, child and other hit receivers', () => {
  const { target } = fixture();
  const result = samplePointerReceivers(target, [
    point('center', 20), point('glyph', 21), point('covered-edge', 22),
    point('empty', 25), point('offscreen', 200),
  ]);
  assert.deepEqual(result, {
    status: 'sampled',
    viewport: { width: 200, height: 100 },
    rectangles: [{ x: 10, y: 10, width: 40, height: 24 }],
    samples: [
      { ...point('center', 20), receiver: 'target', tag: 'button' },
      { ...point('glyph', 21), receiver: 'descendant', tag: 'span' },
      { ...point('covered-edge', 22), receiver: 'other', tag: 'button' },
      { ...point('empty', 25), receiver: 'no-hit' },
      { ...point('offscreen', 200), receiver: 'outside-viewport' },
    ],
  });
  assert.equal(Object.hasOwn(result, 'activation'), false);
  assert.equal(Object.hasOwn(result, 'defect'), false);
});

test('does not infer success from a nominal rectangle or from a same-tag interceptor', () => {
  const { target, hits } = fixture();
  hits.set(20, { localName: 'button' });
  const { rectangles, samples } = samplePointerReceivers(target, [point('center', 20)]);
  assert.equal(rectangles[0].width, 40);
  assert.equal(samples[0].receiver, 'other');
});

test('keeps an independently interactive descendant distinct from activation evidence', () => {
  const { target, child, hits } = fixture();
  child.localName = 'button';
  hits.set(21, child);
  const result = samplePointerReceivers(target, [point('nested', 21)]);
  assert.deepEqual(result.samples, [{ ...point('nested', 21), receiver: 'descendant', tag: 'button' }]);
  assert.equal(Object.hasOwn(result, 'activation'), false);
});

test('rejects duplicate, unbounded, unlabelled and non-finite input', () => {
  const { target } = fixture();
  for (const points of [
    [], [point('center', 20), point('center', 21)],
    [point('center', 20), point('edge', 20)],
    [point('', 20)], [point('edge', Infinity)], [null],
    Array.from({ length: 65 }, (_, index) => point('p' + index, index)),
  ]) assert.throws(() => samplePointerReceivers(target, points), TypeError);
});

test('withholds samples in detached, framed, shadow and zoomed contexts', () => {
  const cases = [
    [({ target }) => { target.isConnected = false; }, 'detached-target'],
    [({ view }) => { view.top = {}; }, 'unsupported-frame-or-root'],
    [({ target }) => { target.getRootNode = () => ({}); }, 'unsupported-frame-or-root'],
    [({ view }) => { view.visualViewport = { scale: 2, offsetLeft: 0, offsetTop: 0 }; },
      'unsupported-visual-viewport'],
    [({ view }) => { view.visualViewport = { scale: 1, offsetLeft: 5, offsetTop: 0 }; },
      'unsupported-visual-viewport'],
    [({ target }) => { target.getClientRects = () => Array(65).fill({}); }, 'fragment-limit'],
  ];
  for (const [change, reason] of cases) {
    const fake = fixture();
    change(fake);
    fake.doc.elementFromPoint = () => assert.fail('Unqualified contexts must not sample.');
    assert.deepEqual(samplePointerReceivers(fake.target, [point('center', 20)]),
      { status: 'unavailable', reason });
  }
});

test('reports intentional and unintended interception identically at the measurement layer', () => {
  const intentional = fixture();
  const unintended = fixture();
  intentional.target.inert = true;
  unintended.target.inert = false;
  intentional.hits.set(20, { localName: 'div', role: 'dialog' });
  unintended.hits.set(20, { localName: 'div', role: 'presentation' });
  // Intent, input routing and control behavior belong to the next evidence stage.
  assert.deepEqual(samplePointerReceivers(intentional.target, [point('center', 20)]),
    samplePointerReceivers(unintended.target, [point('center', 20)]));
  assert.equal(samplePointerReceivers(intentional.target, [point('center', 20)]).samples[0].receiver,
    'other');
});
