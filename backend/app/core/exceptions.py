"""Base domain exceptions. They carry no HTTP types; core/error_handlers.py maps them."""


class DomainError(Exception):
    """A rule of the game or the data was broken. `code` is stable for clients."""

    code = "domain_error"
    message = "Something went wrong"

    def __init__(self, message: str | None = None) -> None:
        self.detail = message or self.message
        super().__init__(self.detail)


class NotFoundError(DomainError):
    code = "not_found"
    message = "Not found"


class ConflictError(DomainError):
    code = "conflict"
    message = "Conflict"


class ForbiddenError(DomainError):
    code = "forbidden"
    message = "Forbidden"


class InvalidInputError(DomainError):
    code = "invalid_input"
    message = "Invalid input"


class TooManyRequestsError(DomainError):
    code = "too_many_requests"
    message = "Too many requests"
