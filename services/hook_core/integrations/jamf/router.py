from fastapi import APIRouter, Depends
from fastapi_utils.cbv import cbv
from pydantic import BaseModel

from common.async_jamf_client.models import JamfCredentials
from services.hook_core.integrations.common.models import AssetResponse, AssetsResponse, ValidateResponse
from services.hook_core.integrations.jamf.models import JamfValidateRequest
from services.hook_core.integrations.jamf.provider import JamfProvider

router = APIRouter()


class AssetsQueryParams(BaseModel):
    url: str
    client_id: str
    client_secret: str


class AssetQueryParams(BaseModel):
    url: str
    client_id: str
    client_secret: str
    asset_id: str


@cbv(router)
class JamfAssetView:
    @router.get("/assets", response_model=AssetsResponse)
    async def list_assets(self, params: AssetsQueryParams = Depends()) -> AssetsResponse:
        provider = JamfProvider(
            credentials=JamfCredentials(client_id=params.client_id, client_secret=params.client_secret, url=params.url)
        )
        return await provider.get_assets()

    @router.get("/assets/{asset_id}", response_model=AssetResponse)
    async def get_asset(self, params: AssetQueryParams = Depends()) -> AssetResponse:
        provider = JamfProvider(
            credentials=JamfCredentials(client_id=params.client_id, client_secret=params.client_secret, url=params.url)
        )
        return await provider.get_asset(params.asset_id)

    @router.post("/validate")
    async def validate_connection(self, body: JamfValidateRequest) -> ValidateResponse:
        try:
            await JamfProvider(
                credentials=JamfCredentials(url=body.url, client_id=body.client_id, client_secret=body.client_secret)
            ).get_assets()
            return ValidateResponse(valid=True)
        except Exception as e:
            return ValidateResponse(valid=False, error=str(e))
