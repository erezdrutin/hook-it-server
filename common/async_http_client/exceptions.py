from enum import Enum
from http import HTTPStatus

from common.async_http_client.models import SessionObjectModel


class AsyncHTTPClientErrorType(Enum):
    TIMEOUT = (HTTPStatus.REQUEST_TIMEOUT, "Request timed out")
    NOT_FOUND = (HTTPStatus.NOT_FOUND, "Resource not found")
    CONNECTION_ERROR = (HTTPStatus.SERVICE_UNAVAILABLE, "Connection error")
    SERVER_ERROR = (HTTPStatus.INTERNAL_SERVER_ERROR, "Server error")

    def __init__(self, status: HTTPStatus, message: str):
        self.status = status
        self.message = message


class AsyncHTTPClientException(Exception):
    def __init__(self, error_type: AsyncHTTPClientErrorType, original_exception: Exception = None, detail: str = None):
        self.error_type = error_type
        self.original_exception = original_exception
        self.detail = detail
        super().__init__(detail or str(original_exception) or error_type.message)


class SessionManagerException(Exception):
    def __init__(self, session_object: SessionObjectModel, exception: Exception):
        self.session_object = session_object
        self.error_code = getattr(exception, "code", None)
        self.error_message = getattr(exception, "message", str(exception))
        self.error = exception
        super().__init__(exception)

    def __str__(self):
        return f"{str(self.session_object)}: {str(self.error)}"
