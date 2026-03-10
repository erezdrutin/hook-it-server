from http import HTTPStatus
from http.client import responses

from fastapi import FastAPI, HTTPException, Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from common.exceptions.models import CustomException


class CustomExceptionMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: FastAPI):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):
        try:
            return await call_next(request)
        except Exception as exc:
            return await self.common_exception_handler(request, exc)

    @staticmethod
    async def common_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        if isinstance(exc, CustomException):
            resolved = exc
            # Log based on status code
            if resolved.status_code >= 500:
                request.app.logger.error(str(resolved))
            elif 400 <= resolved.status_code < 500:
                request.app.logger.info(str(resolved))
            else:
                request.app.logger.debug(str(resolved))
            # Use __str__ for directly thrown CustomWebserverException
            error_message = str(resolved)
        elif isinstance(exc, HTTPException):
            resolved = CustomExceptionMiddleware.handle_http_exception(request, exc)
            error_message = resolved.message
        else:
            resolved = CustomExceptionMiddleware.handle_unknown_exception(request, exc)
            error_message = resolved.message

        return JSONResponse(
            content={
                "error": error_message,
                "error_code": resolved.error_code or str(HTTPStatus.INTERNAL_SERVER_ERROR),
            },
            status_code=resolved.status_code,
        )

    @staticmethod
    def handle_http_exception(request: Request, exc: HTTPException) -> CustomException:
        msg_prefix = f"[{exc.status_code} {responses.get(exc.status_code, 'Unknown error')}]"
        message = f"{msg_prefix}: {exc.detail}"

        if exc.status_code >= 500:
            request.app.logger.error(message)
        elif 400 <= exc.status_code < 500:
            request.app.logger.info(message)
        else:
            request.app.logger.debug(message)

        return CustomException(message=message, status_code=exc.status_code)

    @staticmethod
    def handle_unknown_exception(request: Request, exc: Exception) -> CustomException:
        message = f"Server error: {str(exc)}"
        resolved = CustomException(message=message, original_exception=exc)
        request.app.logger.error(message)
        return resolved
