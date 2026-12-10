"""Domain exception hierarchy.

Core, repositories and pipeline steps raise these exceptions. The HTTP layer
translates them into responses in ``register_exception_handlers``; only auth
dependencies keep using ``HTTPException`` directly.
"""


class AppException(Exception):
    """Base class for every domain exception.

    ``code`` is a stable machine-readable identifier (for example
    ``APPOINTMENT_OVERLAP``) and ``reason`` is an optional human explanation.
    """

    def __init__(self, code: str, reason: str | None = None) -> None:
        self.code = code
        self.reason = reason
        self.message = f"{code}: {reason}" if reason else code
        super().__init__(self.message)


class NotFoundException(AppException):
    """A required resource does not exist."""


class DuplicateException(AppException):
    """An entity with the same unique data already exists."""


class BusinessRuleException(AppException):
    """A domain invariant or business rule was violated."""


class UnauthorizedException(AppException):
    """Authentication or authorization failed inside the domain."""
