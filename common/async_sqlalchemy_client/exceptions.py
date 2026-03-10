from fastapi import status

from common.exceptions.models import CustomException


class DatabaseClientException(CustomException):
    def __init__(self, message: str, original_exception: Exception = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_502_BAD_GATEWAY,
            error_code="DATABASE_CLIENT_ERROR",
            original_exception=original_exception,
        )


class RecordNotFoundException(CustomException):
    def __init__(self, message: str, original_exception: Exception = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="RECORD_NOT_FOUND",
            original_exception=original_exception,
        )


class InvalidOrganizationIdException(CustomException):
    def __init__(self, message: str, original_exception: Exception = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="INVALID_ORGANIZATION_ID",
            original_exception=original_exception,
        )
