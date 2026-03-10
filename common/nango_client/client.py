import aiohttp

NANGO_API_BASE_URL = "https://api.nango.dev"


class NangoClient:
    def __init__(self, secret_key: str, base_url: str = NANGO_API_BASE_URL):
        self._secret_key = secret_key
        self._base_url = base_url

    async def connection_exists(self, connection_id: str, integration_id: str) -> bool:
        async with (
            aiohttp.ClientSession() as session,
            session.get(
                f"{self._base_url}/connection/{connection_id}",
                params={"provider_config_key": integration_id},
                headers={"Authorization": f"Bearer {self._secret_key}"},
            ) as resp,
        ):
            return resp.status == 200

    def oauth_url(self, connection_id: str, integration_id: str, public_key: str) -> str:
        return f"{self._base_url}/oauth/connect/{integration_id}?connection_id={connection_id}&public_key={public_key}"

    async def get_access_token(self, session: aiohttp.ClientSession, connection_id: str, integration_id: str) -> str:
        async with session.get(
            f"{self._base_url}/connection/{connection_id}",
            params={"provider_config_key": integration_id},
            headers={"Authorization": f"Bearer {self._secret_key}"},
        ) as resp:
            resp.raise_for_status()
            data = await resp.json()
            return data["credentials"]["access_token"]
