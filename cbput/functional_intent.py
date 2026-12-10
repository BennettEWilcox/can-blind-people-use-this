"""Structured evidence for functional intent and accessible naming."""
from dataclasses import dataclass
from itertools import combinations
from typing import Literal

from cbput.models import Finding


@dataclass(frozen=True)
class IntentEvidence:
    origin: str
    expression: str
    line: int
    strength: Literal["suggestive", "corroborating", "behavioral"]
    action: str = ""
    target: str = ""

    def __post_init__(self):
        if not self.origin.strip() or not self.expression.strip():
            raise ValueError("Evidence origin and expression are required.")
        if type(self.line) is not int or self.line < 1:
            raise ValueError("Evidence requires a valid source line.")
        if self.strength not in {"suggestive", "corroborating", "behavioral"}:
            raise ValueError("Invalid evidence strength.")


@dataclass(frozen=True)
class FunctionalIntent:
    finding: Finding
    evidence: tuple[IntentEvidence, ...] = ()
    uncertainties: tuple[str, ...] = ()
    conflicts: tuple[str, ...] = ()


# A pair can conflict when both hints refer to the same named target.
# Confirmation and cancellation can each qualify another action.
OPPOSING_ACTIONS = frozenset({
    frozenset(("confirm", "cancel")),
    frozenset(("open", "close")),
    frozenset(("play", "pause")),
    frozenset(("next", "previous")),
})


def aggregate_intent(finding, evidence, *, uncertainties=()):
    """Keep each source hint and describe unresolved interpretations."""
    evidence = tuple(evidence)
    notes = list(uncertainties)
    conflicts = []
    action_targets = {}
    for item in evidence:
        if item.action:
            action_targets.setdefault(item.action, set()).add(item.target)

    if not action_targets:
        notes.append("Insufficient evidence to identify a possible action.")
    elif all(item.strength == "suggestive" for item in evidence if item.action):
        notes.append("Possible actions are based on suggestive evidence only.")

    if len(action_targets) > 1:
        notes.append("Several possible actions are present. Their relationship is unresolved.")
    if any(len(targets - {""}) > 1 for targets in action_targets.values()):
        notes.append("An action is associated with several possible targets.")

    for first, second in combinations(sorted(action_targets), 2):
        if frozenset((first, second)) in OPPOSING_ACTIONS:
            for target in sorted((action_targets[first] & action_targets[second]) - {""}):
                conflicts.append(f"Potentially conflicting action evidence for {target}: {first} and {second}.")

    return FunctionalIntent(finding, evidence, tuple(dict.fromkeys(notes)), tuple(conflicts))
