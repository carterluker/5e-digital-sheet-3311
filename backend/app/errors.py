"""Errors the API turns into responses (see the exception handlers in main.py)."""


class RuleError(ValueError):
    """A request breaks the game rules or refers to content that doesn't fit. Sent as a 422 with the message,
    which is shown to the player."""
