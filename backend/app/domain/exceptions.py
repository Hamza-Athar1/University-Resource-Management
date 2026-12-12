"""Domain exception hierarchy translated into HTTP status codes by outer layers."""


class DomainError(Exception):
    """Base class for all business-rule errors raised during booking operations."""


class ValidationError(DomainError):
    """Input violates a rule such as campus hours (08:00-18:00) or past dates (HTTP 400)."""


class AuthenticationError(DomainError):
    """Email or password is invalid (HTTP 401)."""


class UnauthorizedActionError(DomainError):
    """Actor lacks permission for the requested action (HTTP 403)."""


class NotFoundError(DomainError):
    """Requested user, resource, or booking does not exist (HTTP 404)."""


class BookingConflictError(DomainError):
    """Requested time slot overlaps an already APPROVED booking (HTTP 409)."""


class InvalidStateTransitionError(DomainError):
    """Requested lifecycle transition is illegal from the booking's current state (HTTP 409)."""
