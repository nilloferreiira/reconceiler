class SessionNotFoundError(Exception):
    """Raised when no session exists in the expected location."""


class StaleSessionError(Exception):
    """Raised when source files have changed since the session was saved."""
