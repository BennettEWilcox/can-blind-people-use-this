"""Versioned cases and expectations for the source-level naming benchmark."""

from dataclasses import dataclass

from cbput.name_adequacy import FunctionalAction


@dataclass(frozen=True)
class SourceCase:
    name: str
    source: str
    expected_findings: int
    expected_disposition: str | None
    expected_name: str | None = None
    observed_name: str | None = None
    expected_adequacy: str | None = None


def _panel_case(name, update, disposition, *, label="!", observed=None, adequacy=None, proposed=None):
    return SourceCase(name, f"""
        import gradio as gr
        panel = gr.Accordion(label="Details")
        trigger = gr.Button({label!r})
        trigger.click(lambda: {update}, outputs=panel)
    """, 0 if label == "Hide details" else 1, disposition, proposed, observed, adequacy)


SOURCE_CASES = (
    _panel_case("missing name", "gr.update(visible=False)", "recommend", label="", proposed="Hide Details"),
    _panel_case("symbol-only control", "gr.update(visible=False)", "recommend", proposed="Hide Details"),
    _panel_case("misleading readable name", "gr.update(visible=False)", "review",
                observed="Show details", adequacy="misleading"),
    _panel_case("adequate observed name", "gr.update(visible=False)", "preserve",
                observed="Hide details", adequacy="adequate"),
    _panel_case("adequate readable source control", "gr.update(visible=False)", None, label="Hide details"),
    SourceCase("dialog confirmation and cancellation proxies", '''
        import gradio as gr
        modal = gr.HTML("""<div><button onclick="document.querySelector('#accept').click()">✓</button>
                        <button onclick="document.querySelector('#cancel').click()">✗</button></div>""")
        accept = gr.Button("!", elem_id="accept")
        cancel = gr.Button("?", elem_id="cancel")
        accept.click(lambda: gr.update(visible=False), outputs=modal)
        cancel.click(lambda: gr.update(visible=False), outputs=modal)
    ''', 2, "review"),
    SourceCase("nested decorative image and forwarding control", '''
        import gradio as gr
        panel = gr.Accordion(label="Details")
        gr.HTML("""<button onclick="document.querySelector('#source-trigger').click()">
                   <img alt="" src="decoration.png">Details</button>""")
        trigger = gr.Button("!", elem_id="source-trigger")
        trigger.click(lambda: gr.update(visible=False), outputs=panel)
    ''', 1, "review"),
    SourceCase("indirect callback", """
        import gradio as gr
        def hide():
            return gr.update(visible=False)
        panel = gr.Accordion(label="Details")
        trigger = gr.Button("!")
        trigger.click(lambda: hide(), outputs=panel)
    """, 1, "abstain"),
    _panel_case("insufficient functional evidence", "external_effect()", "abstain"),
    _panel_case("before behavior regression", "gr.update(visible=False)", "preserve",
                observed="Hide details", adequacy="adequate"),
    _panel_case("after behavior regression", "gr.update(visible=True)", "review",
                observed="Hide details", adequacy="misleading"),
)

PLAYBACK_ACTIONS = (
    FunctionalAction("play", "", "Scenario contract for a paused player.", state="paused"),
    FunctionalAction("pause", "", "Scenario contract for a playing player.", state="playing"),
)

STATE_CASES = (
    ("paused playback", "Play", "paused", "adequate"),
    ("playing with stale name", "Play", "playing", "misleading"),
    ("playing with current name", "Pause", "playing", "adequate"),
    ("unknown playback state", "Play", None, "indeterminate"),
)

# Frozen control constructor and event locations. This manifest is used only by the benchmark.
FROZEN_CONTROLS = {
    "acc_reset_btn": (740, 757),
    "gr_deletion_cancel_btn": (818, 5526),
    "gr_deletion_confirm_btn": (819, 5520),
    "gr_override_cancel_btn": (821, 5314),
    "gr_override_confirm_btn": (822, 5322),
}
