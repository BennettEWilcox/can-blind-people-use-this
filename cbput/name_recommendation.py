"""Suggest reviewable accessible names from supported source effects."""

from dataclasses import dataclass
from typing import Literal
import unicodedata

from cbput.analyzers.callback_behavior import ControlBehavior, StateChange
from cbput.rules.gradio import has_readable_text


@dataclass(frozen=True)
class NameRecommendation:
    disposition: Literal["recommend", "preserve", "abstain"]
    name: str | None
    reason: str
    evidence: tuple[StateChange, ...] = ()


def _effect_name(change):
    label = change.target_label.strip()
    if not has_readable_text(label) or any(unicodedata.category(char)[0] == "C" for char in label):
        return None
    if change.property == "visible" and type(change.value) is bool:
        verb = "Show" if change.value else "Hide"
    elif change.component == "Textbox" and change.property == "value" and change.value == "":
        verb = "Clear"
    else:
        return None
    return f"{verb} {label}"


def recommend_name(behavior: ControlBehavior, *, existing_name: str | None = None) -> NameRecommendation:
    """Return a source-backed suggestion or preserve the current name."""
    context = behavior.context
    if any(name and has_readable_text(name) for name in (existing_name, context.label)):
        return NameRecommendation("preserve", None, "Keep the existing readable name.")
    if behavior.proxy_indicators or context.uncertainties or context.finding.remediation_status != "unresolved":
        return NameRecommendation("abstain", None, "Control identity or naming evidence requires review.")
    if len(behavior.callbacks) != 1 or behavior.callbacks[0].event != "click":
        return NameRecommendation("abstain", None, "A single supported click callback was not established.")
    callback = behavior.callbacks[0]
    if callback.uncertainties or len(callback.changes) != 1:
        return NameRecommendation("abstain", None, "A single supported functional effect was not established.", callback.changes)
    name = _effect_name(callback.changes[0])
    if name is None:
        return NameRecommendation("abstain", None, "The effect or its target has no supported name.", callback.changes)
    return NameRecommendation("recommend", name, "The name describes the modeled source effect.", callback.changes)
