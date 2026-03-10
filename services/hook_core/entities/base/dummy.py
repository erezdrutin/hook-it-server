from common.exceptions.models import CustomException


class ResourceNotFoundException(CustomException):
    def __init__(
        self, resource_id: str = None, message: str = "Resource not found", original_exception: Exception = None
    ):
        error_message = message
        if resource_id:
            error_message = f"{message}: {resource_id}"
        super().__init__(
            message=error_message,
            status_code=404,  # Not Found
            error_code="RESOURCE_NOT_FOUND",
            original_exception=original_exception,
        )
