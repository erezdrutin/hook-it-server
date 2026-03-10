from fastapi import HTTPException, Request, Security, status
from fastapi.security import APIKeyHeader, HTTPBearer
from pydantic_settings import BaseSettings

from common.webserver.const import API_KEY_HEADER

# Security schemes for Swagger UI
bearer_scheme = HTTPBearer(auto_error=False)


class APIKeyValidator:
    def __init__(self, settings: BaseSettings):
        self.api_key_header = APIKeyHeader(name=API_KEY_HEADER, auto_error=False)
        self.settings = settings

    async def validate_api_key(
        self, request: Request, api_key: str | None = Security(APIKeyHeader(name=API_KEY_HEADER, auto_error=False))
    ) -> str:
        """Validate the API key from the request header, unless route is whitelisted"""

        if request.url.path.strip("/") in self.settings.whitelisted_routes:
            return "whitelisted"

        # Not whitelisted, proceed with normal API key validation
        if not api_key:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="API Key header is missing")

        if api_key not in self.settings.valid_api_keys:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid API Key")

        return api_key
