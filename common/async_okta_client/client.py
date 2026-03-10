from common.async_http_client.models import SessionObjectModel
from common.async_http_client.session import SessionManager
from common.async_okta_client.consts import OKTA_API_VERSION, OKTA_USERS_ENDPOINT, OKTA_USERS_PAGE_LIMIT
from common.async_okta_client.exceptions import AsyncOktaClientException


class AsyncOktaClient:
    """Async HTTP client for Okta API with SSWS token authentication."""

    def __init__(self, domain: str, api_token: str, session_object: SessionObjectModel):
        self._domain = domain.rstrip("/")
        self._api_token = api_token
        self._session_object = session_object

    @property
    def _base_url(self) -> str:
        if self._domain.startswith("http"):
            return f"{self._domain}/api/{OKTA_API_VERSION}"
        return f"https://{self._domain}/api/{OKTA_API_VERSION}"

    def _auth_headers(self) -> dict[str, str]:
        return {
            "Authorization": f"SSWS {self._api_token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    @staticmethod
    def _extract_after_cursor(link_header: str | None) -> str | None:
        """Extract the 'after' cursor from Okta's Link header pagination."""
        if not link_header:
            return None
        for part in link_header.split(","):
            if 'rel="next"' in part:
                start = part.find("<")
                end = part.find(">")
                if start != -1 and end != -1:
                    url = part[start + 1 : end]
                    for param in url.split("?")[-1].split("&"):
                        if param.startswith("after="):
                            return param.split("=", 1)[1]
        return None

    async def get_all_users(self) -> list[dict]:
        """Fetch all users with cursor-based pagination."""
        try:
            all_users: list[dict] = []
            params: dict[str, str] = {"limit": str(OKTA_USERS_PAGE_LIMIT)}
            session = SessionManager.get_or_create_client_session(self._session_object)
            while True:
                url = f"{self._base_url}{OKTA_USERS_ENDPOINT}"
                async with session.get(url, headers=self._auth_headers(), params=params) as resp:
                    resp.raise_for_status()
                    users = await resp.json()
                    all_users.extend(users)
                    cursor = self._extract_after_cursor(resp.headers.get("Link"))
                    if not cursor:
                        break
                    params["after"] = cursor
            return all_users
        except Exception as e:
            raise AsyncOktaClientException(f"Failed to fetch users: {e}", original_exception=e)

    async def validate_connection(self) -> bool:
        """Test connectivity by fetching a single user."""
        try:
            session = SessionManager.get_or_create_client_session(self._session_object)
            url = f"{self._base_url}{OKTA_USERS_ENDPOINT}"
            async with session.get(url, headers=self._auth_headers(), params={"limit": "1"}) as resp:
                resp.raise_for_status()
                return True
        except Exception as e:
            raise AsyncOktaClientException(f"Failed to validate connection: {e}", original_exception=e)
