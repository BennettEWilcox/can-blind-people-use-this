"""Assess potential accessible names from supported source effects."""

import unicodedata
from dataclasses import dataclass
from typing import Literal

from cbput.analyzers.callback_behavior import ControlBehavior, StateChange
from cbput.name_adequacy import NameAdequacy, action_from_change, assess_name
from cbput.rules.gradio import has_readable_text


@dataclass(frozen=True)
class NamingConfidence:
    detection: str
    interpretation: Literal["source_supported", "insufficient", "ambiguous", "conflicting"]
    recommendation: Literal["source_supported", "withheld", "not_applicable"]


@dataclass(frozen=True)
class NameRecommendation:
    disposition: Literal["recommend", "preserve", "abstain", "review"]
    name: str | None
    reason: str
    confidence: NamingConfidence
    evidence: tuple[StateChange, ...] = ()
    adequacy: NameAdequacy | None = None


def _effect_name(change):
    label = change.target_label.strip()
    if not has_readable_text(label) or any(unicodedata.category(char)[0] in {"C", "Z"} and char != " " for char in label):
        return None
    effect = action_from_change(change)
    return f"{effect.action.capitalize()} {effect.target}" if effect else None


def _interpret(behavior, evidence):
    visible_by_target = {}
    for change in evidence:
        if change.property == "visible":
            visible_by_target.setdefault((change.target, change.target_line), set()).add(change.value)
    if any(values == {True, False} for values in visible_by_target.values()):
        return "conflicting", "Source paths can produce opposite visibility effects on the same target."
    if len(behavior.callbacks) > 1 or len(evidence) > 1:
        return "ambiguous", "Several callbacks or effects need to be distinguished."
    if behavior.context.registry_target:
        return "ambiguous", "A mutable control registry needs independent binding and behavior verification."
    if behavior.proxy_indicators or behavior.context.uncertainties:
        return "ambiguous", "The applicable control or its context needs independent review."
    if (len(behavior.callbacks) != 1 or behavior.callbacks[0].event != "click"
            or behavior.callbacks[0].uncertainties or not evidence):
        return "insufficient", "A single supported click effect was not established."
    return "source_supported", "A single source effect was modeled."


def recommend_name(behavior: ControlBehavior, *, existing_name: str | None = None) -> NameRecommendation:
    """Assess a source-only recommendation without altering existing semantics."""
    context = behavior.context
    detection = context.finding.confidence
    evidence = tuple(dict.fromkeys(change for callback in behavior.callbacks for change in callback.changes))
    interpretation, detail = _interpret(behavior, evidence)
    name_observation = context.label if existing_name is None else existing_name
    action = action_from_change(evidence[0]) if interpretation == "source_supported" else None
    adequacy = assess_name(name_observation, (action,) if action else ())
    if name_observation and has_readable_text(name_observation):
        if adequacy.status == "misleading":
            confidence = NamingConfidence(detection, interpretation, "withheld")
            return NameRecommendation("review", None, adequacy.reason, confidence, evidence, adequacy)
        confidence = NamingConfidence(detection, interpretation, "not_applicable")
        return NameRecommendation("preserve", None, adequacy.reason, confidence, evidence, adequacy)
    if interpretation in {"ambiguous", "conflicting"}:
        confidence = NamingConfidence(detection, interpretation, "withheld")
        return NameRecommendation("review", None, detail, confidence, evidence, adequacy)
    if interpretation == "insufficient":
        confidence = NamingConfidence(detection, interpretation, "withheld")
        return NameRecommendation("abstain", None, detail, confidence, evidence, adequacy)
    if detection != "high" or context.finding.remediation_status != "unresolved":
        confidence = NamingConfidence(detection, interpretation, "withheld")
        return NameRecommendation("review", None, "Detection or existing remediation evidence needs review.", confidence, evidence, adequacy)
    name = _effect_name(evidence[0])
    if name is None:
        confidence = NamingConfidence(detection, interpretation, "withheld")
        return NameRecommendation("abstain", None, "The effect or its target has no supported name.", confidence, evidence, adequacy)
    confidence = NamingConfidence(detection, interpretation, "source_supported")
    return NameRecommendation("recommend", name, "The name describes the modeled source effect and requires rendered verification.", confidence, evidence, adequacy)
