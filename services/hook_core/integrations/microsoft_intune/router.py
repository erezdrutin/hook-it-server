from fastapi import APIRouter, Depends, Request
from fastapi_utils.cbv import cbv
from pydantic import BaseModel

from services.hook_core.integrations.microsoft_intune.models import (
    IntuneAssetResponse,
    IntuneAssetsResponse,
    IntuneCredentials,
)
from services.hook_core.integrations.microsoft_intune.provider import IntuneAssetProvider

router = APIRouter()


class IntuneQueryParams(BaseModel):
    connection_id: str


@cbv(router)
class IntuneAssetView:
    @router.get("/assets", response_model=IntuneAssetsResponse)
    async def list_assets(self, request: Request, params: IntuneQueryParams = Depends()) -> IntuneAssetsResponse:
        provider = IntuneAssetProvider(
            credentials=IntuneCredentials(
                nango_secret_key=request.app.settings.nango_secret_key, connection_id=params.connection_id
            )
        )
        return await provider.get_assets()

    @router.get("/assets/{asset_id}", response_model=IntuneAssetResponse)
    async def get_asset(
        self, request: Request, asset_id: str, params: IntuneQueryParams = Depends()
    ) -> IntuneAssetResponse:
        provider = IntuneAssetProvider(
            credentials=IntuneCredentials(
                nango_secret_key=request.app.settings.nango_secret_key, connection_id=params.connection_id
            )
        )
        return await provider.get_asset(asset_id)
