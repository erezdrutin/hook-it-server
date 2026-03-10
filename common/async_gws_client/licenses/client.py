import asyncio

import aiohttp
from google.auth.transport.requests import Request
from google.oauth2 import service_account

from common.async_gws_client.licenses.consts import (
    ANNUAL_PLAN_NAMES,
    LICENSING_API_BASE_URL,
    NANGO_INTEGRATION_ID,
    RESELLER_API_BASE_URL,
    RESELLER_API_SCOPES,
    SKU_TO_PRODUCT_ID,
)
from common.async_gws_client.licenses.models import Subscription, SubscriptionsResponse
from common.async_gws_client.licenses.normalization import normalize_subscription_seats
from common.async_gws_client.utils import fetch_all_pages
from common.models import LoggerType
from common.nango_client import NangoClient


class AsyncGWSClient:
    def __init__(self, secrets_path: str, admin_email: str, nango_client: NangoClient | None = None):
        self._credentials = service_account.Credentials.from_service_account_file(
            secrets_path, scopes=RESELLER_API_SCOPES, subject=admin_email
        )
        self._nango_client = nango_client

    def _get_headers(self) -> dict:
        if not self._credentials.valid:
            self._credentials.refresh(Request())
        return {"Authorization": f"Bearer {self._credentials.token}", "Content-Type": "application/json"}

    async def _fetch_subscriptions(self, params: dict = None) -> list[Subscription]:
        subscriptions: list[Subscription] = []
        async with aiohttp.ClientSession() as session:
            pages = await fetch_all_pages(
                session=session,
                url=f"{RESELLER_API_BASE_URL}/subscriptions",
                headers=self._get_headers(),
                params=params,
            )
            for page in pages:
                response = SubscriptionsResponse(**page)
                if response.subscriptions:
                    subscriptions.extend(response.subscriptions)
        return [normalize_subscription_seats(sub) for sub in subscriptions]

    async def get_all_subscriptions(self, logger: LoggerType) -> list[Subscription]:
        subscriptions = await self._fetch_subscriptions()
        logger.info(f"Fetched {len(subscriptions)} total subscriptions")
        return subscriptions

    async def get_customer_subscriptions(self, customer_id: str, logger: LoggerType) -> list[Subscription]:
        subscriptions = await self._fetch_subscriptions(params={"customerId": customer_id})
        logger.info(f"Fetched {len(subscriptions)} subscriptions for customer {customer_id}")
        return subscriptions

    async def change_subscription_seats(
        self, subscription: Subscription, new_seat_count: int, logger: LoggerType
    ) -> Subscription:
        """https://developers.google.com/workspace/admin/reseller/v1
        /how-tos/manage_subscriptions#update_a_subscriptions_seats"""
        plan_name = subscription.plan.planName if subscription.plan else None
        if plan_name in ANNUAL_PLAN_NAMES:
            seats_payload = {"numberOfSeats": new_seat_count}
        else:
            seats_payload = {"maximumNumberOfSeats": new_seat_count}

        customer_id = subscription.customerId
        subscription_id = subscription.subscriptionId
        async with (
            aiohttp.ClientSession() as session,
            session.post(
                f"{RESELLER_API_BASE_URL}/customers/{customer_id}/subscriptions/{subscription_id}/changeSeats",
                headers=self._get_headers(),
                json=seats_payload,
            ) as res,
        ):
            res.raise_for_status()
            data = await res.json()

        logger.info(f"Updated seats for customer {customer_id}, subscription {subscription_id}: {seats_payload}")
        return normalize_subscription_seats(Subscription(**data))

    async def get_sku_license_users(
        self, connection_id: str, customer_id: str, sku_ids: list[str]
    ) -> dict[str, list[str]]:
        unknown = [s for s in sku_ids if s not in SKU_TO_PRODUCT_ID]
        if unknown:
            raise ValueError(unknown[0])

        async with aiohttp.ClientSession() as session:
            access_token = await self._nango_client.get_access_token(session, connection_id, NANGO_INTEGRATION_ID)

            async def fetch_sku(sku_id: str) -> tuple:
                pages = await fetch_all_pages(
                    session=session,
                    url=f"{LICENSING_API_BASE_URL}/product/{SKU_TO_PRODUCT_ID[sku_id]}/sku/{sku_id}/users",
                    headers={"Authorization": f"Bearer {access_token}"},
                    params={"customerId": customer_id, "maxResults": 1000},
                )
                return sku_id, [u["userId"] for page in pages for u in page.get("items", [])]

            pairs = await asyncio.gather(*(fetch_sku(s) for s in sku_ids))

        return dict(pairs)
