import assert from 'node:assert/strict';
import test from 'node:test';
import { comparePointerTrials } from './pointer-trial-evidence.mjs';

const reference = {
  run:'browser-run', state:'light-320-wrap', action:'select-code',
  point:'clear-glyph', receiver:'descendant', outcome:'completed',
};
const sample = {
  ...reference, point:'covered-glyph', receiver:'other', outcome:'not-completed',
};

test('reports an observed missed action with another hit receiver, without claiming cause', () => {
  assert.equal(comparePointerTrials(reference,sample),'miss-with-other-receiver');
  assert.equal(comparePointerTrials(reference,{...sample,receiver:'target'}),'miss-at-target-or-descendant');
});

test('a different receiver can still complete the intended action', () => {
  assert.equal(comparePointerTrials(reference,{...sample,outcome:'completed'}),'both-completed');
});

test('withholds comparisons when controls fail or input evidence is unobserved or mismatched', () => {
  for (const invalid of [
    {...sample,outcome:'unobserved'}, {...sample,receiver:'outside-viewport'},
    {...sample,receiver:'no-hit'}, {...sample,action:'copy'},
    {...sample,run:'another'}, {...sample,state:'dark'},
    {...sample,point:reference.point}, {...sample,run:''}, null,
  ]) assert.equal(comparePointerTrials(reference,invalid),'inconclusive');
  assert.equal(comparePointerTrials({...reference,outcome:'not-completed'},sample),'inconclusive');
  assert.equal(comparePointerTrials({...reference,receiver:'other'},sample),'inconclusive');
});
