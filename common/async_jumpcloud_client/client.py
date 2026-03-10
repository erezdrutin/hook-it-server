from typing import Any

from common.async_http_client.client import AsyncHTTPClient
from common.async_http_client.exceptions import AsyncHTTPClientException
from common.async_http_client.models import HttpRequestType, SessionObjectModel
from common.async_jumpcloud_client.consts import (
    JUMPCLOUD_API_BASE_URL,
    JUMPCLOUD_SYSTEM_INSIGHTS_ENDPOINT,
    JUMPCLOUD_SYSTEM_USERS_ENDPOINT,
    JUMPCLOUD_SYSTEMS_ENDPOINT,
    JUMPCLOUD_USERS_ENDPOINT,
)
from common.async_jumpcloud_client.exceptions import AsyncJumpCloudClientException
from common.async_jumpcloud_client.models import (
    JumpCloudHardwareInfo,
    JumpCloudNormalizedSystem,
    JumpCloudSystem,
    JumpCloudSystemsData,
    JumpCloudUser,
)


class AsyncJumpCloudClient:
    """Async HTTP client for JumpCloud API with API key authentication."""

    def __init__(self, api_key: str, session_object: SessionObjectModel):
        self._api_key = api_key
        self._http = AsyncHTTPClient(base_url=JUMPCLOUD_API_BASE_URL, session_object=session_object)

    def _auth_headers(self) -> dict[str, str]:
        return {"x-api-key": self._api_key, "Accept": "application/json", "Content-Type": "application/json"}

    async def _request(self, method: str, endpoint: str, **kwargs: Any) -> Any:
        headers = {**self._auth_headers(), **kwargs.pop("headers", {})}
        return await self._http.make_request(
            HttpRequestType(method.upper()), f"/{endpoint.lstrip('/')}", headers=headers, **kwargs
        )

    async def get_normalized_systems(self) -> list[JumpCloudNormalizedSystem]:
        """Fetch systems, hardware, and user associations, returning fully normalized objects."""
        data = await self.get_systems()
        result = []
        for raw_system in data.systems:
            system = JumpCloudSystem.model_validate(raw_system)
            raw_hw = data.hardware_map.get(system.id)
            hw = JumpCloudHardwareInfo.model_validate(raw_hw) if raw_hw else None
            raw_user = data.system_users.get(system.id)
            user = JumpCloudUser.model_validate(raw_user) if raw_user else None
            result.append(JumpCloudNormalizedSystem.from_raw(system, hw, user))
        return result

    async def get_all_users(self) -> list[dict]:
        """Fetch all system users."""
        try:
            data = await self._request("GET", JUMPCLOUD_USERS_ENDPOINT)
            return data.get("results", [])
        except Exception as e:
            raise AsyncJumpCloudClientException(f"Failed to fetch users: {e}", original_exception=e)

    async def get_systems(self) -> JumpCloudSystemsData:
        """Fetch systems, hardware info, and user associations."""
        try:
            systems_data = await self._request("GET", JUMPCLOUD_SYSTEMS_ENDPOINT)
            hardware_data = await self._request("GET", JUMPCLOUD_SYSTEM_INSIGHTS_ENDPOINT)
            users_data = await self._request("GET", JUMPCLOUD_USERS_ENDPOINT)

            systems = systems_data.get("results", [])
            hardware_map = {info["system_id"]: info for info in hardware_data if "system_id" in info}
            users_map = {user["_id"]: user for user in users_data.get("results", [])}

            system_users: dict[str, dict] = {}
            for system in systems:
                try:
                    endpoint = JUMPCLOUD_SYSTEM_USERS_ENDPOINT.format(system_id=system["id"])
                    assoc = await self._request("GET", endpoint)
                    if (
                        assoc
                        and assoc[0].get("paths", [[]])[0]
                        and assoc[0]["paths"][0][0].get("to", {}).get("type") == "user"
                    ):
                        user_id = assoc[0]["paths"][0][0]["to"].get("id")
                        if user_id and user_id in users_map:
                            system_users[system["id"]] = users_map[user_id]
                except (AsyncHTTPClientException, IndexError, KeyError):
                    pass

            return JumpCloudSystemsData(systems=systems, hardware_map=hardware_map, system_users=system_users)
        except AsyncJumpCloudClientException:
            raise
        except Exception as e:
            raise AsyncJumpCloudClientException(f"Failed to fetch systems: {e}", original_exception=e)
