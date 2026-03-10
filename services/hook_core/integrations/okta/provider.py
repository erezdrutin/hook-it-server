from common.async_http_client.models import SessionObjectModel
from common.async_okta_client.client import AsyncOktaClient
from common.async_okta_client.models import OktaUser
from services.hook_core.integrations.common.models import ValidateResponse
from services.hook_core.integrations.okta.models import OktaNormalizedUser

SESSION_OBJECT = SessionObjectModel(session_id="okta")


class OktaProvider:
    def __init__(self, domain: str, api_token: str):
        self.client = AsyncOktaClient(domain=domain, api_token=api_token, session_object=SESSION_OBJECT)

    async def get_users(self) -> list[OktaNormalizedUser]:
        raw_users = await self.client.get_all_users()
        return [OktaNormalizedUser.from_okta_user(OktaUser.model_validate(u)) for u in raw_users]

    async def validate_connection(self) -> ValidateResponse:
        try:
            await self.client.validate_connection()
            return ValidateResponse(valid=True)
        except Exception as e:
            return ValidateResponse(valid=False, error=str(e))
