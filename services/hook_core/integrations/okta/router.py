from fastapi import APIRouter, Request
from fastapi_utils.cbv import cbv

from services.hook_core.integrations.common.models import UserModel, ValidateResponse
from services.hook_core.integrations.okta.models import ValidateConnectionRequest
from services.hook_core.integrations.okta.provider import OktaProvider

router = APIRouter()


@cbv(router)
class OktaView:
    @router.get("/users")
    async def get_users(self, request: Request, domain: str, api_token: str) -> list[UserModel]:
        provider = OktaProvider(domain=domain, api_token=api_token)
        return await provider.get_users()

    @router.post("/validate")
    async def validate_connection(self, request: Request, body: ValidateConnectionRequest) -> ValidateResponse:
        provider = OktaProvider(domain=body.domain, api_token=body.api_token)
        return await provider.validate_connection()
