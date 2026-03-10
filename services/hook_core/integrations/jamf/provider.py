from common.async_http_client.models import SessionObjectModel
from common.async_jamf_client.client import AsyncJamfClient
from common.async_jamf_client.exceptions import AsyncJamfClientException
from common.async_jamf_client.models import JamfCredentials, JamfNormalizedComputer
from services.hook_core.integrations.common.models import (
    AssetModel,
    AssetResponse,
    AssetsResponse,
    AssetUserModel,
    LocationModel,
    ProductModel,
    ShipmentModel,
    SiteModel,
    StorageModel,
    SupplierModel,
)

SESSION_OBJECT = SessionObjectModel(session_id="jamf")
_CONST_SITE = "jamf-synced"


class JamfProvider:
    def __init__(self, credentials: JamfCredentials):
        self.client = AsyncJamfClient(credentials, SESSION_OBJECT)

    async def get_assets(self) -> AssetsResponse:
        try:
            computers = await self.client.get_computers()
            return _build_response(computers)
        except AsyncJamfClientException:
            raise
        except Exception as e:
            raise AsyncJamfClientException(f"Failed to fetch assets: {e}", original_exception=e)

    async def get_asset(self, asset_id: str) -> AssetResponse:
        try:
            computer = await self.client.get_computer(asset_id)
            response = _build_response([computer])
            return AssetResponse(
                asset=response.assets[0],
                product=response.products[0] if response.products else ProductModel(id="", name="Unknown"),
            )
        except AsyncJamfClientException:
            raise
        except Exception as e:
            raise AsyncJamfClientException(f"Failed to fetch asset {asset_id}: {e}", original_exception=e)


def _build_response(computers: list[JamfNormalizedComputer]) -> AssetsResponse:
    """Map normalized Jamf computers to a fully populated AssetsResponse with refs."""
    products: dict[str, ProductModel] = {}
    assets: list[AssetModel] = []
    sites: dict[str, SiteModel] = {_CONST_SITE: SiteModel(name=_CONST_SITE, source="jamf")}
    locations: dict[tuple[str, str], LocationModel] = {}
    users: dict[str, AssetUserModel] = {}
    storages: dict[str, StorageModel] = {}
    suppliers: dict[str, SupplierModel] = {_CONST_SITE: SupplierModel(name=_CONST_SITE, source="jamf")}
    shipments: dict[str, ShipmentModel] = {
        _CONST_SITE: ShipmentModel(name=_CONST_SITE, source="jamf", site_ref=_CONST_SITE, supplier_ref=_CONST_SITE)
    }

    for computer in computers:
        if computer.model_id:
            products[computer.model_id.lower()] = ProductModel(
                id=computer.model_id,
                name=computer.model_name or computer.model_id,
                brand=computer.brand,
                platform=computer.platform,
                description=computer.model_description,
                tags=computer.model_tags,
                source="jamf",
            )

        site_ref = computer.site or _CONST_SITE
        if computer.site:
            sites[computer.site.lower()] = SiteModel(name=computer.site, source="jamf")

        if computer.location:
            locations[(computer.location.lower(), site_ref.lower())] = LocationModel(
                name=computer.location, site_ref=site_ref, source="jamf"
            )

        if computer.has_user and computer.user_email:
            user_ref = computer.user_email.lower()
            storage_ref = None
            asset_site_ref = None
            asset_location_ref = None
            users[user_ref] = AssetUserModel(email=computer.user_email, source="jamf")
        else:
            user_ref = None
            storage_ref = _CONST_SITE
            asset_site_ref = site_ref
            asset_location_ref = computer.location
            storages[_CONST_SITE] = StorageModel(name=_CONST_SITE, site_ref=_CONST_SITE, source="jamf")

        if computer.vendor:
            supplier_ref = computer.vendor.lower()
            suppliers[supplier_ref] = SupplierModel(name=computer.vendor, source="jamf")
        else:
            supplier_ref = _CONST_SITE

        assets.append(
            AssetModel(
                id=computer.id,
                serial=computer.serial,
                status=computer.status,
                source="jamf",
                tags=computer.tags,
                checkin_date=computer.checkin_date,
                checkout_date=computer.checkout_date,
                created_at=computer.created_at,
                product_ref=computer.model_id or None,
                user_ref=user_ref,
                storage_ref=storage_ref,
                site_ref=asset_site_ref,
                location_ref=asset_location_ref,
                supplier_ref=supplier_ref,
                shipment_ref=_CONST_SITE,
            )
        )

    return AssetsResponse(
        assets=assets,
        products=list(products.values()),
        sites=list(sites.values()),
        locations=list(locations.values()),
        users=list(users.values()),
        storages=list(storages.values()),
        suppliers=list(suppliers.values()),
        shipments=list(shipments.values()),
    )
