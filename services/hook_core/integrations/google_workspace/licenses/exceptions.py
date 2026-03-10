from fastapi import status

from common.exceptions.models import CustomException


class CustomerSubscriptionsNotFoundException(CustomException):
    def __init__(self, customer_id: str, original_exception: Exception = None):
        super().__init__(
            message=f"No subscriptions found for customer '{customer_id}'",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="SUBSCRIPTIONS_NOT_FOUND",
            original_exception=original_exception,
        )


class UnknownSkuException(CustomException):
    def __init__(self, sku_id: str):
        super().__init__(
            message=f"Unknown SKU '{sku_id}' — no product mapping found",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="UNKNOWN_SKU",
        )


class SeatUpdateFailedException(CustomException):
    def __init__(self, customer_id: str, subscription_id: str, original_exception: Exception = None):
        super().__init__(
            message=f"Failed to update seats for customer '{customer_id}', subscription '{subscription_id}'",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            error_code="SEAT_UPDATE_FAILED",
            original_exception=original_exception,
        )
