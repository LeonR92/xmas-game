from app.core.exceptions import (
    ForbiddenError,
    InvalidInputError,
    NotFoundError,
    TooManyRequestsError,
)


class ReviewDisabled(NotFoundError):
    code = "not_found"
    message = "Not found"


class WrongPassphrase(ForbiddenError):
    code = "wrong_passphrase"
    message = "Wrong or missing admin passphrase"


class TooManyAttempts(TooManyRequestsError):
    code = "too_many_attempts"
    message = "Too many wrong tries. Wait a minute."


class InvalidStatusFilter(InvalidInputError):
    code = "invalid_status"
    message = "Status must be unreviewed, good, broken or needs_check"
