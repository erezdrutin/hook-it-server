import asyncio

from common.async_gws_client.licenses.client import AsyncGWSClient
from common.async_gws_client.licenses.models import Subscription
from common.models import LoggerType
from services.hook_core.integrations.google_workspace.licenses.exceptions import (
    CustomerSubscriptionsNotFoundException,
    SeatUpdateFailedException,
    UnknownSkuException,
)


class GoogleLicenseHandler:
    def __init__(self, client: AsyncGWSClient):
        self.client = client

    async def get_all_subscriptions(
        self, logger: LoggerType, customer_ids: list[str] | None = None
    ) -> list[Subscription]:
        if customer_ids:
            results = await asyncio.gather(
                *(self.client.get_customer_subscriptions(cid, logger=logger) for cid in customer_ids)
            )
            return [sub for subs in results for sub in subs]
        return await self.client.get_all_subscriptions(logger=logger)

    async def get_customer_subscriptions(self, customer_id: str, logger: LoggerType) -> list[Subscription]:
        subscriptions = await self.client.get_customer_subscriptions(customer_id, logger=logger)
        if not subscriptions:
            raise CustomerSubscriptionsNotFoundException(customer_id)
        return subscriptions

    async def update_subscription_seats(
        self, customer_id: str, subscription_id: str, seats: int, logger: LoggerType
    ) -> Subscription:
        try:
            subscriptions = await self.client.get_customer_subscriptions(customer_id, logger=logger)
            subscription = next((s for s in subscriptions if s.subscriptionId == subscription_id), None)
            if not subscription:
                raise CustomerSubscriptionsNotFoundException(customer_id)

            return await self.client.change_subscription_seats(subscription, seats, logger=logger)
        except (CustomerSubscriptionsNotFoundException, SeatUpdateFailedException):
            raise
        except Exception as e:
            raise SeatUpdateFailedException(customer_id, subscription_id, original_exception=e)

    async def get_sku_license_users(
        self, connection_id: str, customer_id: str, sku_ids: list[str], logger: LoggerType
    ) -> dict[str, list[str]]:
        try:
            result = await self.client.get_sku_license_users(connection_id, customer_id, sku_ids)
        except ValueError as e:
            raise UnknownSkuException(str(e)) from e
        logger.info(f"Fetched license users for {len(sku_ids)} SKUs, customer {customer_id}")
        return result
