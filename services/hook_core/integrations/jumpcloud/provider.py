from common.async_http_client.models import SessionObjectModel
from common.async_jumpcloud_client.client import AsyncJumpCloudClient
from common.async_jumpcloud_client.exceptions import AsyncJumpCloudClientException
from common.async_jumpcloud_client.models import JumpCloudNormalizedSystem, JumpCloudUser
from services.hook_core.integrations.common.models import (
    AssetModel,
    AssetResponse,
    AssetsResponse,
    AssetUserModel,
    ProductModel,
    ShipmentModel,
    SiteModel,
    StorageModel,
    SupplierModel,
)
from services.hook_core.integrations.jumpcloud.models import JumpCloudNormalizedUser

SESSION_OBJECT = SessionObjectModel(session_id="jumpcloud")
_CONST_SITE = "jumpcloud-synced"


class JumpCloudProvider:
    def __init__(self, api_key: str):
        self.client = AsyncJumpCloudClient(api_key=api_key, session_object=SESSION_OBJECT)

    async def get_users(self) -> list[JumpCloudNormalizedUser]:
        raw_users = await self.client.get_all_users()
        return [JumpCloudNormalizedUser.from_jumpcloud_user(JumpCloudUser.model_validate(u)) for u in raw_users]

    async def get_assets(self) -> AssetsResponse:
        try:
            systems = await self.client.get_normalized_systems()
            return _build_response(systems)
        except AsyncJumpCloudClientException:
            raise
        except Exception as e:
            raise AsyncJumpCloudClientException(f"Failed to fetch assets: {e}", original_exception=e)

    async def get_asset(self, asset_id: str) -> AssetResponse | None:
        try:
            systems = await self.client.get_normalized_systems()
            system = next((s for s in systems if s.id == asset_id), None)
            if system is None:
                return None
            response = _build_response([system])
            return AssetResponse(
                asset=response.assets[0],
                product=response.products[0] if response.products else ProductModel(id="", name="Unknown"),
            )
        except AsyncJumpCloudClientException:
            raise
        except Exception as e:
            raise AsyncJumpCloudClientException(f"Failed to fetch asset {asset_id}: {e}", original_exception=e)


def _build_response(systems: list[JumpCloudNormalizedSystem]) -> AssetsResponse:
    """Map normalized JumpCloud systems to a fully populated AssetsResponse with refs."""
    products: dict[str, ProductModel] = {}
    assets: list[AssetModel] = []
    sites: dict[str, SiteModel] = {_CONST_SITE: SiteModel(name=_CONST_SITE, source="jumpcloud")}
    users: dict[str, AssetUserModel] = {}
    storages: dict[str, StorageModel] = {}
    suppliers: dict[str, SupplierModel] = {_CONST_SITE: SupplierModel(name=_CONST_SITE, source="jumpcloud")}
    shipments: dict[str, ShipmentModel] = {
        _CONST_SITE: ShipmentModel(name=_CONST_SITE, source="jumpcloud", site_ref=_CONST_SITE, supplier_ref=_CONST_SITE)
    }

    for system in systems:
        if system.model_id:
            products[system.model_id.lower()] = ProductModel(
                id=system.model_id,
                name=system.model_name,
                brand=system.brand,
                description=system.model_description,
                tags=system.model_tags,
                source="jumpcloud",
            )

        if system.has_user and system.user_email:
            user_ref = system.user_email.lower()
            storage_ref = None
            asset_site_ref = None
            users[user_ref] = AssetUserModel(email=system.user_email, source="jumpcloud")
        else:
            user_ref = None
            storage_ref = _CONST_SITE
            asset_site_ref = _CONST_SITE
            storages[_CONST_SITE] = StorageModel(name=_CONST_SITE, site_ref=_CONST_SITE, source="jumpcloud")

        assets.append(
            AssetModel(
                id=system.id,
                serial=system.serial,
                status=system.status,
                source="jumpcloud",
                tags=system.tags,
                checkin_date=system.checkin_date,
                checkout_date=system.checkout_date,
                created_at=system.created_at,
                product_ref=system.model_id or None,
                user_ref=user_ref,
                storage_ref=storage_ref,
                site_ref=asset_site_ref,
                supplier_ref=_CONST_SITE,
                shipment_ref=_CONST_SITE,
            )
        )

    return AssetsResponse(
        assets=assets,
        products=list(products.values()),
        sites=list(sites.values()),
        locations=[],
        users=list(users.values()),
        storages=list(storages.values()),
        suppliers=list(suppliers.values()),
        shipments=list(shipments.values()),
    )
