"""Central mapping of domain exceptions to HTTP responses."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.exceptions import (
    ConflictError,
    DomainError,
    ForbiddenError,
    InvalidInputError,
    NotFoundError,
    TooManyRequestsError,
)

STATUS_BY_KIND: tuple[tuple[type[DomainError], int], ...] = (
    (NotFoundError, 404),
    (ConflictError, 409),
    (ForbiddenError, 403),
    (InvalidInputError, 422),
    (TooManyRequestsError, 429),
)


def status_for(error: DomainError) -> int:
    for kind, status in STATUS_BY_KIND:
        if isinstance(error, kind):
            return status
    return 400


def websocket_close_code(error: DomainError) -> int:
    """Application close codes: 4404 unknown, 4401 not allowed, 4400 other."""
    if isinstance(error, NotFoundError):
        return 4404
    if isinstance(error, ForbiddenError):
        return 4401
    return 4400


def error_body(error: DomainError) -> dict[str, str]:
    return {"code": error.code, "message": error.detail}


async def handle_domain_error(request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, DomainError)
    return JSONResponse(status_code=status_for(error), content={"error": error_body(error)})


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(DomainError, handle_domain_error)
