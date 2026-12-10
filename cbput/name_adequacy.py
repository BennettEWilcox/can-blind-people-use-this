"""Assess an observed name against explicit functional evidence."""

from dataclasses import dataclass
import re
from typing import Literal

from cbput.analyzers.callback_behavior import StateChange
from cbput.rules.gradio import has_readable_text


@dataclass(frozen=True)
class FunctionalAction:
    action: str
    target: str
    provenance: str
    state: str | None = None


@dataclass(frozen=True)
class NameAdequacy:
    status: Literal["missing", "misleading", "adequate", "indeterminate"]
    reason: str
    evidence: tuple[FunctionalAction, ...] = ()


_OPPOSITES = (
    ("show", "hide"), ("play", "pause"), ("enable", "disable"),
    ("mute", "unmute"), ("expand", "collapse"), ("start", "stop"),
    ("connect", "disconnect"), ("open", "close"), ("confirm", "cancel"),
)
_ALIASES = {"display": "show", "conceal": "hide"}


def action_from_change(change: StateChange) -> FunctionalAction | None:
    target = change.target_label.strip()
    if not has_readable_text(target):
        return None
    if change.property == "visible" and type(change.value) is bool:
        action = "show" if change.value else "hide"
    elif change.component == "Textbox" and change.property == "value" and change.value == "":
        action = "clear"
    else:
        return None
    return FunctionalAction(action, target, f"Return at line {change.line}, output defined at line {change.target_line}.")


def _words(text):
    return tuple(re.findall(r"[^\W_]+", text.casefold()))


def assess_name(name: str | None, actions: tuple[FunctionalAction, ...], *, state: str | None = None) -> NameAdequacy:
    """Use one evidenced action and target in the applicable state.

    None means the name was not observed. An empty string means the supplied
    observation found no name. Stateful evidence requires an observed state.
    """
    if name is None:
        return NameAdequacy("indeterminate", "An accessible name has not been observed.")
    if not name.strip():
        return NameAdequacy("missing", "The supplied name is empty.")
    if not has_readable_text(name):
        return NameAdequacy("indeterminate", "Symbol-only text does not establish the accessible name or its meaning.")
    candidates = tuple(item for item in actions if item.state is None or item.state == state)
    meanings = {(item.action, _words(item.target)) for item in candidates}
    if len(meanings) != 1 or any(not item.provenance.strip() for item in candidates):
        return NameAdequacy("indeterminate", "The applicable action and target are not established.", candidates)
    if state is None and any(item.state is not None for item in actions):
        return NameAdequacy("indeterminate", "The applicable control state has not been established.", actions)
    words = _words(name)
    if not words:
        return NameAdequacy("indeterminate", "The name does not expose an interpretable action.", candidates)
    verb, *target_words = words
    verb = _ALIASES.get(verb, verb)
    action, target = next(iter(meanings))
    same_target = target == tuple(target_words)
    if same_target and verb == action:
        return NameAdequacy("adequate", "The name describes the evidenced action in this context.", candidates)
    if same_target and ((verb, action) in _OPPOSITES or (action, verb) in _OPPOSITES):
        return NameAdequacy("misleading", "The name describes the opposite of the evidenced action.", candidates)
    return NameAdequacy("indeterminate", "The name's functional meaning needs review.", candidates)
