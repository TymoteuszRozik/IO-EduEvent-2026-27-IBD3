class NotFoundError(Exception):
    """Raised when a requested resource does not exist."""


class ConflictError(Exception):
    """Raised when an operation violates a uniqueness or state constraint."""


class ValidationError(Exception):
    """Raised when input parameters fail domain validation."""
