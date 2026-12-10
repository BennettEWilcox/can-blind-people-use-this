"""Interpret source identifiers as suggestive functional evidence."""
import re

GENERIC_TOKENS = frozenset({
    "gr", "gradio", "btn", "button", "click", "onclick", "handler",
    "callback", "on", "ui",
})
ACTION_ALIASES = {
    "del": "delete", "deletion": "delete", "delete": "delete", "prev": "previous",
    **{action: action for action in (
        "remove", "reset", "restore", "save", "cancel", "confirm", "stop",
        "send", "submit", "play", "pause", "download", "upload", "export",
        "import", "edit", "search", "close", "open", "next", "previous",
        "clear", "refresh", "convert", "switch", "preview",
    )},
}


def identifier_tokens(identifier):
    """Split common identifier conventions without assigning intent."""
    if not isinstance(identifier, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", identifier):
        return ()
    text = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", identifier)
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", text)
    return tuple(token.lower() for token in re.findall(r"[A-Za-z]+|[0-9]+", text))

def interpret_identifier(identifier):
    """Return possible action and target tokens, not a verified name."""
    tokens = tuple(token for token in identifier_tokens(identifier) if token not in GENERIC_TOKENS)
    actions = tuple(dict.fromkeys(
        ACTION_ALIASES[token] for token in tokens if token in ACTION_ALIASES
    ))
    targets = tuple(token for token in tokens if token not in ACTION_ALIASES and not token.isdigit())
    return actions, targets
