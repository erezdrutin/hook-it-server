from typing import Any

from pydantic import BaseModel


class MessageRequest(BaseModel):
    connection_id: str
    message: str


class ChannelMessageRequest(MessageRequest):
    channel: str


class UserMessageRequest(MessageRequest):
    user_id: str


class RichMessageRequest(BaseModel):
    connection_id: str
    channel: str
    text: str
    blocks: list[dict[str, Any]]


class AuthenticatedUserMessageRequest(BaseModel):
    connection_id: str
    message: str
