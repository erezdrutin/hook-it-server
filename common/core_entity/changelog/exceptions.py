from __future__ import annotations

from common.exceptions.models import CustomException


class ChangelogException(CustomException):
    def __init__(self, message: str, original_exception: Exception | None = None):
        super().__init__(
            message=message, status_code=500, error_code="CHANGELOG_ERROR", original_exception=original_exception
        )
