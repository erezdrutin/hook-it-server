from common.exceptions.models import CustomException


class AsyncJamfClientException(CustomException):
    def __init__(self, message: str, original_exception: Exception = None):
        super().__init__(
            message=message, status_code=502, error_code="JAMF_ERROR", original_exception=original_exception
        )
