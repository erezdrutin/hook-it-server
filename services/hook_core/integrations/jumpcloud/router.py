from fastapi import APIRouter, HTTPException, Request
from fastapi_utils.cbv import cbv

from services.hook_core.integrations.common.models import AssetResponse, AssetsResponse, UserModel, ValidateResponse
from services.hook_core.integrations.jumpcloud.models import JumpCloudValidateRequest
from services.hook_core.integrations.jumpcloud.provider import JumpCloudProvider

router = APIRouter()


@cbv(router)
class JumpCloudView:
    @router.get("/users")
    async def get_users(self, request: Request, api_key: str) -> list[UserModel]:
        provider = JumpCloudProvider(api_key=api_key)
        return await provider.get_users()

    @router.get("/assets")
    async def get_assets(self, request: Request, api_key: str) -> AssetsResponse:
        provider = JumpCloudProvider(api_key=api_key)
        return await provider.get_assets()

    @router.get("/assets/{asset_id}")
    async def get_asset(self, request: Request, asset_id: str, api_key: str) -> AssetResponse:
        provider = JumpCloudProvider(api_key=api_key)
        result = await provider.get_asset(asset_id)
        if result is None:
            raise HTTPException(status_code=404, detail=f"Asset {asset_id} not found")
        return result

    @router.post("/validate")
    async def validate_connection(self, body: JumpCloudValidateRequest) -> ValidateResponse:
        try:
            await JumpCloudProvider(api_key=body.api_key).get_users()
            return ValidateResponse(valid=True)
        except Exception as e:
            return ValidateResponse(valid=False, error=str(e))
