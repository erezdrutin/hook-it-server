import aiohttp

from common.async_gws_client.users.consts import ADMIN_API_BASE_URL, NANGO_INTEGRATION_ID
from common.async_gws_client.users.models import GoogleUserParams, GoogleWorkspaceUser
from common.async_gws_client.utils import fetch_all_pages
from common.nango_client import NangoClient


class GWSUsersClient:
    def __init__(self, nango_client: NangoClient):
        self.nango = nango_client

    async def get_users(self, connection_id: str, params: GoogleUserParams) -> list[GoogleWorkspaceUser]:
        async with aiohttp.ClientSession() as session:
            token = await self.nango.get_access_token(session, connection_id, NANGO_INTEGRATION_ID)
            headers = {"Authorization": f"Bearer {token}"}
            pages = await fetch_all_pages(
                session, f"{ADMIN_API_BASE_URL}/admin/directory/v1/users", headers, params.model_dump(exclude_none=True)
            )
        items = [item for page in pages for item in page.get("users", [])]
        return [GoogleWorkspaceUser.model_validate(item) for item in items]

    async def get_user(self, connection_id: str, user_id: str) -> GoogleWorkspaceUser:
        async with aiohttp.ClientSession() as session:
            token = await self.nango.get_access_token(session, connection_id, NANGO_INTEGRATION_ID)
            headers = {"Authorization": f"Bearer {token}"}
            async with session.get(f"{ADMIN_API_BASE_URL}/admin/directory/v1/users/{user_id}", headers=headers) as resp:
                resp.raise_for_status()
                data = await resp.json()
        return GoogleWorkspaceUser.model_validate(data)
