from common.async_entra_client.consts import GRAPH_API_BASE_URL, GRAPH_API_VERSION, GRAPH_USERS_ENDPOINT
from common.async_entra_client.exceptions import AsyncEntraClientException
from common.async_http_client.client import AsyncHTTPClient
from common.async_http_client.models import HttpRequestType, SessionObjectModel


class AsyncEntraClient:
    """Async HTTP client for the Microsoft Graph API (Entra ID)."""

    def __init__(self, token: str, session_object: SessionObjectModel):
        self._token = token
        self._http = AsyncHTTPClient(
            base_url=f"{GRAPH_API_BASE_URL}/{GRAPH_API_VERSION}", session_object=session_object
        )

    def _auth_headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._token}"}

    async def get_users(self, params: dict[str, str | int] | None = None) -> dict:
        """Fetch users from Microsoft Graph API."""
        try:
            return await self._http.make_request(
                HttpRequestType.GET, GRAPH_USERS_ENDPOINT, headers=self._auth_headers(), params=params
            )
        except Exception as e:
            raise AsyncEntraClientException(f"Failed to fetch users: {e}", original_exception=e)

    async def get_user(self, user_id: str) -> dict:
        """Fetch a single user from Microsoft Graph API."""
        try:
            return await self._http.make_request(
                HttpRequestType.GET, f"{GRAPH_USERS_ENDPOINT}/{user_id}", headers=self._auth_headers()
            )
        except Exception as e:
            raise AsyncEntraClientException(f"Failed to fetch user {user_id}: {e}", original_exception=e)
