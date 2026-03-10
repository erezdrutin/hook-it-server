class AuthenticationError(Exception):
    """Raised when JWT verification fails (invalid, expired, malformed)."""


class AuthorizationError(Exception):
    """Raised when the request lacks required permissions (bad API key, etc.)."""
