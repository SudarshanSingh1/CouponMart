from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .logging import logger


class APIException(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code


def add_exception_handlers(app: FastAPI):
    @app.exception_handler(APIException)
    async def api_exception_handler(request: Request, exc: APIException):
        logger.error(f"API Error: {exc.message}")
        return JSONResponse(
            status_code=exc.status_code,
            content={"message": "Something went wrong. Please try again."},
        )

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        logger.error(f"Unhandled Error: {str(exc)}", exc_info=True)
        return JSONResponse(
            status_code=500, content={"message": "Something went wrong. Please try again."}
        )
