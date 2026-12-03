from typing import Any, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError, SQLAlchemyError

from .logging import logger


class APIException(Exception):
    def __init__(
        self,
        message: str,
        status_code: int = 400,
        error_code: str = "BAD_REQUEST",
        headers: Optional[dict[str, str]] = None,
        extra: Optional[dict[str, Any]] = None,
    ):
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.headers = headers or {}
        self.extra = extra or {}


class AuthConfigurationError(APIException):
    def __init__(self, message: str = "Authentication service is misconfigured."):
        super().__init__(
            message=message,
            status_code=503,
            error_code="AUTH_CONFIGURATION_ERROR",
        )


class EmailConfigurationError(APIException):
    def __init__(self, message: str = "Email verification service is not configured."):
        super().__init__(
            message=message,
            status_code=503,
            error_code="EMAIL_SERVICE_UNCONFIGURED",
        )


class EmailDeliveryError(APIException):
    def __init__(
        self,
        message: str = "Unable to deliver verification email right now. Please try again.",
    ):
        super().__init__(
            message=message,
            status_code=503,
            error_code="EMAIL_DELIVERY_FAILED",
        )


def add_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(APIException)
    async def api_exception_handler(request: Request, exc: APIException):
        logger.warning(
            "API Error [%s] %s %s -> %s (%s)",
            exc.status_code,
            request.method,
            request.url.path,
            exc.error_code,
            exc.message,
        )
        payload: dict[str, Any] = {
            "message": exc.message,
            "error_code": exc.error_code,
        }
        if exc.extra:
            payload.update(exc.extra)
        return JSONResponse(
            status_code=exc.status_code,
            content=payload,
            headers=exc.headers or None,
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        detail = exc.detail
        message = detail if isinstance(detail, str) else "Request could not be processed."
        return JSONResponse(
            status_code=exc.status_code,
            content={"message": message, "error_code": "HTTP_ERROR"},
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        errors = []
        for err in exc.errors():
            loc = [str(part) for part in err.get("loc", []) if part != "body"]
            field = ".".join(loc) if loc else "request"
            msg = str(err.get("msg", "Invalid input"))
            if msg.startswith("Value error, "):
                msg = msg.removeprefix("Value error, ")
            errors.append({"field": field, "message": msg})
        first_message = errors[0]["message"] if errors else "Invalid request payload."
        return JSONResponse(
            status_code=422,
            content={
                "message": first_message,
                "error_code": "VALIDATION_ERROR",
                "errors": errors,
            },
        )

    @app.exception_handler(OperationalError)
    async def db_operational_error_handler(request: Request, exc: OperationalError):
        logger.error("Database connection error on %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=503,
            content={
                "message": "Service temporarily unavailable. Please try again in a moment.",
                "error_code": "DATABASE_UNAVAILABLE",
            },
        )

    @app.exception_handler(SQLAlchemyError)
    async def sqlalchemy_error_handler(request: Request, exc: SQLAlchemyError):
        logger.error(
            "Database query error on %s %s: %s",
            request.method,
            request.url.path,
            type(exc).__name__,
        )
        return JSONResponse(
            status_code=500,
            content={
                "message": "An unexpected server error occurred. Please try again.",
                "error_code": "INTERNAL_ERROR",
            },
        )

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        logger.error(
            "Unhandled Error on %s %s: %s",
            request.method,
            request.url.path,
            str(exc),
            exc_info=True,
        )
        return JSONResponse(
            status_code=500,
            content={
                "message": "Something went wrong. Please try again.",
                "error_code": "INTERNAL_ERROR",
            },
        )
