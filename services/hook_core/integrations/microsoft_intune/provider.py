import json
from pathlib import Path

from services.hook_core.integrations.common.providers import AssetProvider
from services.hook_core.integrations.microsoft_intune.models import (
    IntuneAssetModel,
    IntuneAssetResponse,
    IntuneAssetsResponse,
    IntuneCredentials,
    IntuneDevice,
    IntuneDeviceResponse,
    IntuneError,
    IntuneProductModel,
)

_MOCK_DIR = Path(__file__).parent


class IntuneAssetProvider(AssetProvider):
    def __init__(self, credentials: IntuneCredentials):
        self.provider_id = "microsoft-entra-id"
        self.connection_id = credentials.connection_id
        self.nango_secret_key = credentials.nango_secret_key

    async def get_assets(self) -> IntuneAssetsResponse:
        try:
            # TODO: Replace mock data with real Intune API calls via Nango OAuth
            # credentials = await self.nango.get_credentials(...)
            # response = await self.http.request("GET", "/v1.0/deviceManagement/managedDevices", ...)
            with open(_MOCK_DIR / "mock_assets.json") as f:
                raw_response = json.load(f)

            response = IntuneDeviceResponse.model_validate(raw_response)
            devices = [response.value] if isinstance(response.value, IntuneDevice) else response.value

            products_dict = {}
            assets = []

            for device in devices:
                device_data = device.model_dump()
                product = IntuneProductModel.model_validate(device_data)
                asset = IntuneAssetModel.model_validate(device_data)

                products_dict[product.id] = product
                assets.append(asset)

            return IntuneAssetsResponse(assets=assets, products=list(products_dict.values()))
        except IntuneError:
            raise
        except Exception as e:
            raise IntuneError(f"Failed to fetch assets: {e}", original_exception=e)

    async def get_asset(self, asset_id: str) -> IntuneAssetResponse:
        try:
            with open(_MOCK_DIR / "mock_asset.json") as f:
                raw_response = json.load(f)

            response = IntuneDeviceResponse.model_validate(raw_response)
            device = response.value if isinstance(response.value, IntuneDevice) else response.value[0]
            device_data = device.model_dump()

            return IntuneAssetResponse(
                asset=IntuneAssetModel.model_validate(device_data),
                product=IntuneProductModel.model_validate(device_data),
            )
        except IntuneError:
            raise
        except Exception as e:
            raise IntuneError(f"Failed to fetch asset {asset_id}: {e}", original_exception=e)
