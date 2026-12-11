"""Corroborate one observed dialog path without extending correction eligibility."""

import ast
from dataclasses import dataclass
from hashlib import sha256
import re

from cbput.analyzers.callback_behavior import investigate_control
from cbput.analyzers.context import ContextBindings
from cbput.analyzers.modal_proxy import click_forwarding
from cbput.dialog_state import StateAssignment, trace_state_assignment
from cbput.dialog_template import find_template_definition, template_renderer
from cbput.template_arguments import ArgumentStep, trace_template_arguments


@dataclass(frozen=True)
class DialogObservation:
    """Measurements from one controlled runtime execution of original source."""

    run_id: str
    source_sha256: str
    caller_line: int
    parameter: str
    state_expression: str
    observed_value: str
    rendered_action: str
    forwarding_target: str
    callback_line: int
    unique_action: bool
    unique_target: bool
    observed_events: int
    expected_outcome_observed: bool


@dataclass(frozen=True)
class DialogCorroboration:
    observation: DialogObservation
    argument_provenance: tuple[ArgumentStep, ...]
    forwarding_line: int
    state_assignment: StateAssignment | None = None


def corroborate_dialog_observation(source, finding, observation, *, imported_bindings=None):
    """Bind a runtime observation to matching source sites, for this run only.

    A corroboration neither resolves future mutable values nor authorizes an edit.
    """
    if (sha256(source).hexdigest() != observation.source_sha256
            or not observation.run_id.strip() or not observation.rendered_action.strip()
            or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", observation.observed_value)
            or not observation.unique_action or not observation.unique_target
            or observation.observed_events != 1 or not observation.expected_outcome_observed):
        return None
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, UnicodeError):
        return None
    behavior = investigate_control(tree, finding, imported_bindings)
    if behavior is None:
        return None
    links = [link for link in behavior.proxy_relationships if link.kind == "click forwarding"]
    callbacks = [callback for callback in behavior.callbacks if callback.event == "click"]
    if len(links) != 1 or len(callbacks) != 1:
        return None
    link, = links
    callback, = callbacks
    if (link.target != observation.forwarding_target
            or link.certainty != "conditional template match"
            or callback.definition_line != observation.callback_line
            or any("Multiple source declarations" in note for note in behavior.proxy_indicators)):
        return None
    template = find_template_definition(tree, link.line)
    renderer = template_renderer(template) if template is not None else None
    if renderer is None:
        return None
    parameter, render = renderer
    if parameter != observation.parameter:
        return None
    markup, _ = render(observation.observed_value)
    rendered_tree = ast.parse(repr(markup))
    rendered_links = click_forwarding(rendered_tree, ContextBindings(rendered_tree), link.target)
    if len(rendered_links) != 1:
        return None
    arguments = trace_template_arguments(tree, template, observation.parameter, record_state_reads=True)
    matching = [
        argument for argument in arguments or ()
        if argument.value is None and argument.caller_line == observation.caller_line
        and argument.provenance[-1].expression == observation.state_expression
    ]
    if len(matching) != 1:
        return None
    argument, = matching
    read = argument.provenance[-1]
    assignment = trace_state_assignment(
        tree, read_line=read.line, expression=read.expression, caller_line=argument.caller_line,
    )
    if assignment is not None and assignment.value != observation.observed_value:
        return None
    return DialogCorroboration(observation, argument.provenance, link.line, assignment)
