/** Summarize matched measured pointer trials without deciding intent or eligibility. */
export function comparePointerTrials(reference, sampled) {
  const outcomes = ['completed', 'not-completed', 'unobserved'];
  const receivers = ['target', 'descendant', 'other', 'no-hit', 'outside-viewport'];
  const ready = trial => trial
    && typeof trial.run === 'string' && trial.run.trim().length > 0
    && typeof trial.state === 'string' && trial.state.trim().length > 0
    && typeof trial.action === 'string' && trial.action.trim().length > 0
    && typeof trial.point === 'string' && trial.point.trim().length > 0
    && outcomes.includes(trial.outcome) && receivers.includes(trial.receiver);

  if (!ready(reference) || !ready(sampled)
      || reference.run !== sampled.run || reference.state !== sampled.state
      || reference.action !== sampled.action || reference.point === sampled.point
      || reference.receiver !== 'target' && reference.receiver !== 'descendant'
      || reference.outcome !== 'completed' || sampled.outcome === 'unobserved'
      || sampled.receiver === 'outside-viewport' || sampled.receiver === 'no-hit') {
    return 'inconclusive';
  }
  if (sampled.outcome === 'completed') return 'both-completed';
  return sampled.receiver === 'other' ? 'miss-with-other-receiver' : 'miss-at-target-or-descendant';
}
