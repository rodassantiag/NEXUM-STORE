class DomainError(Exception):
    """Base exception for business-rule violations."""


class AuthenticationError(DomainError):
    """Raised when credentials or tokens are invalid."""


class AuthorizationError(DomainError):
    """Raised when a role cannot execute an operation."""


class NotFoundError(DomainError):
    """Raised when a requested aggregate does not exist."""


class InsufficientStockError(DomainError):
    """Raised when a sale would oversell inventory."""


class AppointmentConflictError(DomainError):
    """Raised when a technician already has an appointment in the requested slot."""


class InvalidAppointmentError(DomainError):
    """Raised when an appointment request is structurally valid but not schedulable."""
