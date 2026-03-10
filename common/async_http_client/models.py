from enum import Enum

from pydantic import BaseModel, Field

from common.async_http_client.consts import SESSION_CLIENT_TIMEOUT, SESSION_CONNECTOR_SIZE_POOL


class HttpRequestType(Enum):
    GET = "GET"
    POST = "POST"
    PATCH = "PATCH"
    DELETE = "DELETE"


class SessionObjectModel(BaseModel):
    session_id: str
    timeout: int | None = Field(default=SESSION_CLIENT_TIMEOUT)
    pool_size: int | None = Field(default=SESSION_CONNECTOR_SIZE_POOL)

    def __str__(self):
        return f"{self.session_id}-{self.timeout}-{self.pool_size}"
