from fastapi import status


class CustomException(Exception):
    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        error_code: str = None,
        original_exception: Exception = None,
    ):
        self.status_code = status_code
        self.message = message
        self.error_code = error_code
        self.original_exception = original_exception
        super().__init__(message)

    def __str__(self):
        return f"[{self.error_code}] {self.message}".strip()

    def __getstate__(self):
        return {
            "status_code": self.status_code,
            "message": self.message,
            "error_code": self.error_code,
            "original_exception": str(self.original_exception) if self.original_exception else None,
        }
