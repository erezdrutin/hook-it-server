from datetime import datetime, timedelta
from typing import Any

from common.async_http_client.client import AsyncHTTPClient
from common.async_http_client.models import HttpRequestType, SessionObjectModel
from common.async_jamf_client.consts import (
    JAMF_COMPUTERS_INVENTORY_ENDPOINT,
    JAMF_COMPUTERS_INVENTORY_SECTIONS,
    JAMF_OAUTH_TOKEN_ENDPOINT,
)
from common.async_jamf_client.exceptions import AsyncJamfClientException
from common.async_jamf_client.models import JamfAuth, JamfCredentials, JamfNormalizedComputer


class AsyncJamfClient:
    """Async HTTP client for Jamf Pro API with OAuth token management."""

    def __init__(self, credentials: JamfCredentials, session_object: SessionObjectModel):
        self.base_url = credentials.url.rstrip("/")
        self.credentials = credentials
        self._auth: JamfAuth | None = None
        self._http = AsyncHTTPClient(base_url=self.base_url, session_object=session_object)

    async def _ensure_auth(self) -> str:
        """Obtain or refresh the OAuth access token."""
        if not self._auth or datetime.now() >= self._auth.expires_at:
            try:
                data = await self._http.make_request(
                    HttpRequestType.POST,
                    JAMF_OAUTH_TOKEN_ENDPOINT,
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    data={
                        "client_id": self.credentials.client_id,
                        "client_secret": self.credentials.client_secret,
                        "grant_type": "client_credentials",
                    },
                )
                self._auth = JamfAuth(
                    access_token=data["access_token"],
                    expires_at=datetime.now() + timedelta(seconds=data["expires_in"] - 1),
                )
            except AsyncJamfClientException:
                raise
            except Exception as e:
                raise AsyncJamfClientException(f"Failed to authenticate with Jamf: {e}", original_exception=e)
        return self._auth.access_token

    async def get_computers(self) -> list[JamfNormalizedComputer]:
        """Fetch and normalize all computers from the Jamf inventory."""
        response = await self.request(
            "GET", f"{JAMF_COMPUTERS_INVENTORY_ENDPOINT}?section={JAMF_COMPUTERS_INVENTORY_SECTIONS}"
        )
        return [JamfNormalizedComputer.model_validate(c) for c in response.get("results", [])]

    async def get_computer(self, computer_id: str) -> JamfNormalizedComputer:
        """Fetch and normalize a single computer by ID."""
        response = await self.request(
            "GET", f"{JAMF_COMPUTERS_INVENTORY_ENDPOINT}/{computer_id}?section={JAMF_COMPUTERS_INVENTORY_SECTIONS}"
        )
        return JamfNormalizedComputer.model_validate(response)

    async def request(self, method: str, path: str, **kwargs: Any) -> dict:
        """Make an authenticated request to the Jamf Pro API."""
        try:
            token = await self._ensure_auth()
            headers = {"Authorization": f"Bearer {token}", "Accept": "application/json", **kwargs.pop("headers", {})}
            return await self._http.make_request(
                HttpRequestType(method.upper()), f"/{path.lstrip('/')}", headers=headers, **kwargs
            )
        except AsyncJamfClientException:
            raise
        except Exception as e:
            raise AsyncJamfClientException(f"Jamf API request failed: {e}", original_exception=e)
