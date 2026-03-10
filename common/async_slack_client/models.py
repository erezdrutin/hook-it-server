from typing import Any

from pydantic import BaseModel


class SlackMessagePayload(BaseModel):
    channel: str
    text: str
    blocks: list[dict[str, Any]] | None = None


class SlackMessageResponse(BaseModel):
    ok: bool
    ts: str | None = None
    channel: str | None = None
    error: str | None = None
