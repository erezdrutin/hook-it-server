from common.async_gws_client.users.client import GWSUsersClient
from common.async_gws_client.users.models import GoogleUserParams
from common.nango_client.client import NangoClient
from services.hook_core.integrations.common.models import UserModel


class GoogleWorkspaceProvider:
    PROVIDER_ID = "google-workspace"

    def __init__(self, nango_secret_key: str):
        self._client = GWSUsersClient(nango_client=NangoClient(secret_key=nango_secret_key))

    async def get_users(self, connection_id: str, params: GoogleUserParams) -> list[UserModel]:
        users = await self._client.get_users(connection_id, params)
        return [UserModel(**user.model_dump()) for user in users]

    async def get_user(self, connection_id: str, user_id: str) -> UserModel:
        user = await self._client.get_user(connection_id, user_id)
        return UserModel(**user.model_dump())
