from fastapi import status

from common.exceptions.models import CustomException


class PriorityClientException(CustomException):
    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        error_code: str = "PRIORITY_CLIENT_ERROR",
        original_exception: Exception = None,
    ):
        super().__init__(
            message=message, status_code=status_code, error_code=error_code, original_exception=original_exception
        )


class PriorityOrderCreationException(PriorityClientException):
    """Exception raised when order creation fails in Priority system."""

    def __init__(
        self,
        message: str = "Failed to create order in Priority system",
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        error_code: str = "PRIORITY_ORDER_CREATION_ERROR",
        original_exception: Exception = None,
    ):
        super().__init__(
            message=message, status_code=status_code, error_code=error_code, original_exception=original_exception
        )
