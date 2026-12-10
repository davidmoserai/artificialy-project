"""Translate application and domain errors into HTTP responses."""

from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.domain.errors import InvalidStartError
from app.map_parsing.errors import MapParseError, UnsupportedMapFormatError
from app.services.errors import NoMapLoadedError

_STATUS_BY_ERROR: dict[type[Exception], int] = {
    UnsupportedMapFormatError: status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
    MapParseError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    InvalidStartError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    NoMapLoadedError: status.HTTP_409_CONFLICT,
}


def register_error_handlers(app: FastAPI) -> None:
    for error_type, status_code in _STATUS_BY_ERROR.items():
        app.add_exception_handler(error_type, _responder(status_code))


def _responder(status_code: int) -> Callable[[Request, Exception], Awaitable[JSONResponse]]:
    async def respond(_: Request, error: Exception) -> JSONResponse:
        return JSONResponse(status_code=status_code, content={"detail": str(error)})

    return respond
