"""Application exceptions and consistent FastAPI error handlers."""

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.schemas.common import ErrorResponse


class AppError(Exception):
    """Base application error rendered into a structured ErrorResponse."""

    def __init__(
        self,
        detail: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        code: str = "bad_request",
    ) -> None:
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code
        self.code = code


class UnauthorizedError(AppError):
    """Raised when authentication credentials are missing, expired, or invalid."""

    def __init__(self, detail: str = "Authentication required.") -> None:
        super().__init__(
            detail=detail,
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="unauthorized",
        )


class ForbiddenError(AppError):
    """Raised when the user does not own or have access to a resource."""

    def __init__(self, detail: str = "You do not have access to this resource.") -> None:
        super().__init__(
            detail=detail,
            status_code=status.HTTP_403_FORBIDDEN,
            code="forbidden",
        )


class NotFoundError(AppError):
    """Raised when a requested resource does not exist."""

    def __init__(self, detail: str = "Resource not found.") -> None:
        super().__init__(
            detail=detail,
            status_code=status.HTTP_404_NOT_FOUND,
            code="not_found",
        )


class UpstreamServiceError(AppError):
    """Raised when Supabase or an external backend dependency fails."""

    def __init__(self, detail: str = "Upstream database service error.") -> None:
        super().__init__(
            detail=detail,
            status_code=status.HTTP_502_BAD_GATEWAY,
            code="upstream_error",
        )


def register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers for consistent JSON error responses."""

    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        payload = ErrorResponse(
            status_code=exc.status_code,
            code=exc.code,
            detail=exc.detail,
        )
        return JSONResponse(status_code=exc.status_code, content=payload.model_dump())

    @app.exception_handler(HTTPException)
    async def handle_http_exception(
        _request: Request, exc: HTTPException
    ) -> JSONResponse:
        payload = ErrorResponse(
            status_code=exc.status_code,
            code="http_error",
            detail=str(exc.detail),
        )
        return JSONResponse(status_code=exc.status_code, content=payload.model_dump())

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        sanitized_errors = [
            {
                "loc": [str(part) for part in err.get("loc", ())],
                "msg": str(err.get("msg", "Invalid input")),
                "type": str(err.get("type", "value_error")),
            }
            for err in exc.errors()
        ]
        payload = ErrorResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="validation_error",
            detail="Request validation failed.",
            errors=sanitized_errors,
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=payload.model_dump(),
        )
