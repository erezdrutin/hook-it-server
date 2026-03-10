from fastapi import APIRouter, Query, Request
from fastapi_utils.cbv import cbv

from common.async_gws_client.licenses.client import AsyncGWSClient
from common.async_gws_client.licenses.consts import NANGO_CONNECTION_ID
from common.async_gws_client.licenses.models import Subscription
from common.nango_client import NangoClient
from services.hook_core.integrations.google_workspace.licenses.handler import GoogleLicenseHandler
from services.hook_core.settings import settings

router = APIRouter()
GOOGLE_LICENSE_CLIENT = AsyncGWSClient(
    secrets_path=settings.google_license_secrets_path,
    admin_email=settings.google_license_admin_email,
    nango_client=NangoClient(secret_key=settings.nango_secret_key),
)
GOOGLE_LICENSE_HANDLER = GoogleLicenseHandler(client=GOOGLE_LICENSE_CLIENT)


@cbv(router)
class LicenseView:
    @router.get("/subscriptions", description="Returns all customers' subscriptions (license counts)")
    async def get_all_subscriptions(
        self,
        request: Request,
        customer_ids: list[str] | None = Query(default=None, description="Filter by specific customer IDs"),
    ) -> list[Subscription]:
        return await GOOGLE_LICENSE_HANDLER.get_all_subscriptions(logger=request.app.logger, customer_ids=customer_ids)

    @router.get("/subscriptions/{customer_id}", description="Returns subscriptions for a specific customer")
    async def get_customer_subscriptions(self, request: Request, customer_id: str) -> list[Subscription]:
        return await GOOGLE_LICENSE_HANDLER.get_customer_subscriptions(customer_id, logger=request.app.logger)

    @router.get(
        "/license-users/{customer_id}", description="Returns all users per SKU for a customer, via Nango OAuth."
    )
    async def get_sku_license_users(
        self,
        request: Request,
        customer_id: str,
        sku_ids: list[str] = Query(..., description="SKU IDs to fetch license users for"),
    ) -> dict[str, list[str]]:
        return await GOOGLE_LICENSE_HANDLER.get_sku_license_users(
            connection_id=NANGO_CONNECTION_ID, customer_id=customer_id, sku_ids=sku_ids, logger=request.app.logger
        )

    @router.post(
        "/subscriptions/{customer_id}/{subscription_id}/seats",
        description="Update the seat count for a subscription. "
        "The correct seat field is determined automatically based on the plan type.",
    )
    async def update_subscription_seats(
        self,
        request: Request,
        customer_id: str,
        subscription_id: str,
        seats: int = Query(..., description="The new seat count"),
    ) -> Subscription:
        return await GOOGLE_LICENSE_HANDLER.update_subscription_seats(
            customer_id=customer_id, subscription_id=subscription_id, seats=seats, logger=request.app.logger
        )
