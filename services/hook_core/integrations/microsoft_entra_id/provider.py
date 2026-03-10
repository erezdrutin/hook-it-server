from common.async_entra_client.client import AsyncEntraClient
from common.async_http_client.models import SessionObjectModel
from common.async_http_client.session import SessionManager
from common.nango_client.client import NangoClient
from services.hook_core.integrations.common.models import UserModel
from services.hook_core.integrations.microsoft_entra_id.models import (
    MicrosoftEntraIdUser,
    MicrosoftEntraResponse,
    MicrosoftEntraUserParams,
)

SESSION_OBJECT = SessionObjectModel(session_id="entra")


class MicrosoftEntraProvider:
    PROVIDER_ID = "microsoft-entra-id"

    def __init__(self, nango_secret_key: str):
        self.nango = NangoClient(secret_key=nango_secret_key)

    async def get_users(self, connection_id: str, params: MicrosoftEntraUserParams) -> list[UserModel]:
        session = SessionManager.get_or_create_client_session(SESSION_OBJECT)
        token = await self.nango.get_access_token(session, connection_id, self.PROVIDER_ID)
        client = AsyncEntraClient(token=token, session_object=SESSION_OBJECT)
        data = await client.get_users(params=params.to_query_params())
        response = MicrosoftEntraResponse.model_validate(data)
        return [UserModel(**user.model_dump()) for user in response.users]

    async def get_user(self, connection_id: str, user_id: str) -> UserModel:
        session = SessionManager.get_or_create_client_session(SESSION_OBJECT)
        token = await self.nango.get_access_token(session, connection_id, self.PROVIDER_ID)
        client = AsyncEntraClient(token=token, session_object=SESSION_OBJECT)
        data = await client.get_user(user_id)
        user = MicrosoftEntraIdUser.model_validate(data)
        return UserModel(**user.model_dump())
