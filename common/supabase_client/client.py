from supabase import AsyncClient, acreate_client
from supabase_auth.types import ClaimsResponse

from common.supabase_client.exceptions import AuthenticationError


class SupabaseClient:
    def __init__(self, url: str, key: str):
        self._url = url
        self._key = key
        self._client: AsyncClient | None = None

    async def _get_client(self) -> AsyncClient:
        if self._client is None:
            self._client = await acreate_client(self._url, self._key)
        return self._client

    async def verify_token(self, token: str) -> ClaimsResponse:
        """Verify a JWT and return claims. Uses JWKS for local verification with asymmetric keys."""
        client = await self._get_client()
        response = await client.auth.get_claims(jwt=token)
        if response is None:
            raise AuthenticationError("Invalid or expired token")
        return response
