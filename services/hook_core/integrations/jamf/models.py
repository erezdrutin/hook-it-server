from pydantic import BaseModel

from common.async_jamf_client.exceptions import AsyncJamfClientException

# Re-export for backward compatibility in tests/router
JamfError = AsyncJamfClientException


class JamfValidateRequest(BaseModel):
    url: str
    client_id: str
    client_secret: str
