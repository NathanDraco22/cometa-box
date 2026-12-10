import re

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse

from appointment_business.core.exceptions import (
    AppException,
    BusinessRuleException,
    DuplicateException,
    NotFoundException,
    UnauthorizedException,
)

_CODE_PREFIX = re.compile(r"^(?P<code>[A-Z][A-Z0-9_]*):\s*")


def _app_exception_response(
    exc: AppException, status_code: int
) -> JSONResponse:
    """Build a response that exposes the stable domain ``code``.

    ``detail`` keeps the historical ``"CODE: reason"`` string so existing
    clients remain compatible, while ``code`` and ``reason`` let new clients
    map the error without inspecting the HTTP status.
    """

    return JSONResponse(
        status_code=status_code,
        content={
            "detail": str(exc),
            "code": exc.code,
            "reason": exc.reason,
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Map domain exceptions to HTTP responses.

    Auth and dependency code keeps raising ``HTTPException``; everything below
    the controller layer speaks the domain exception language.
    """

    @app.exception_handler(NotFoundException)
    async def not_found_handler(
        request: Request, exc: NotFoundException
    ) -> JSONResponse:
        return _app_exception_response(exc, status.HTTP_404_NOT_FOUND)

    @app.exception_handler(DuplicateException)
    async def duplicate_handler(
        request: Request, exc: DuplicateException
    ) -> JSONResponse:
        return _app_exception_response(exc, status.HTTP_409_CONFLICT)

    @app.exception_handler(UnauthorizedException)
    async def unauthorized_handler(
        request: Request, exc: UnauthorizedException
    ) -> JSONResponse:
        return _app_exception_response(exc, status.HTTP_401_UNAUTHORIZED)

    @app.exception_handler(BusinessRuleException)
    async def business_rule_handler(
        request: Request, exc: BusinessRuleException
    ) -> JSONResponse:
        return _app_exception_response(exc, status.HTTP_400_BAD_REQUEST)

    @app.exception_handler(AppException)
    async def app_exception_handler(
        request: Request, exc: AppException
    ) -> JSONResponse:
        return _app_exception_response(exc, status.HTTP_400_BAD_REQUEST)

    @app.exception_handler(HTTPException)
    async def http_exception_handler(
        request: Request, exc: HTTPException
    ) -> JSONResponse:
        if exc.status_code == status.HTTP_401_UNAUTHORIZED:
            code = "UNAUTHORIZED"
        elif exc.status_code == status.HTTP_403_FORBIDDEN:
            code = "FORBIDDEN"
        else:
            code = "HTTP_ERROR"

        reason: str | None = (
            exc.detail if isinstance(exc.detail, str) else None
        )

        # Dependencies may raise HTTPException with a stable domain code in
        # the detail (``"CODE: reason"``). Surface that code instead of the
        # generic status-based one.
        if isinstance(exc.detail, str):
            match = _CODE_PREFIX.match(exc.detail)
            if match is not None:
                code = match.group("code")
                reason = exc.detail[match.end() :].strip() or None

        return JSONResponse(
            status_code=exc.status_code,
            content={
                "detail": exc.detail,
                "code": code,
                "reason": reason,
            },
            headers=exc.headers,
        )
