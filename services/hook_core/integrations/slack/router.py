from fastapi import APIRouter, Body, Request
from fastapi_utils.cbv import cbv

from services.hook_core.integrations.common.models import NotificationResponse
from services.hook_core.integrations.slack.models import (
    AuthenticatedUserMessageRequest,
    ChannelMessageRequest,
    RichMessageRequest,
    UserMessageRequest,
)
from services.hook_core.integrations.slack.provider import SlackNotificationProvider

router = APIRouter()


@cbv(router)
class SlackNotificationView:
    @router.post("/messages/channel")
    async def send_channel_message(
        self, request: Request, payload: ChannelMessageRequest = Body(...)
    ) -> NotificationResponse:
        provider = SlackNotificationProvider(nango_secret_key=request.app.settings.nango_secret_key)
        return await provider.send_channel_message(
            connection_id=payload.connection_id, channel=payload.channel, message=payload.message
        )

    @router.post("/messages/user")
    async def send_user_message(
        self, request: Request, payload: UserMessageRequest = Body(...)
    ) -> NotificationResponse:
        provider = SlackNotificationProvider(nango_secret_key=request.app.settings.nango_secret_key)
        return await provider.send_user_message(
            connection_id=payload.connection_id, user_id=payload.user_id, message=payload.message
        )

    @router.post("/messages/rich")
    async def send_rich_message(
        self, request: Request, payload: RichMessageRequest = Body(...)
    ) -> NotificationResponse:
        provider = SlackNotificationProvider(nango_secret_key=request.app.settings.nango_secret_key)
        return await provider.send_rich_message(
            connection_id=payload.connection_id, channel=payload.channel, text=payload.text, blocks=payload.blocks
        )

    @router.post("/messages/me")
    async def send_authenticated_user_message(
        self, request: Request, payload: AuthenticatedUserMessageRequest = Body(...)
    ) -> NotificationResponse:
        provider = SlackNotificationProvider(nango_secret_key=request.app.settings.nango_secret_key)
        return await provider.send_authenticated_user_message(
            connection_id=payload.connection_id, message=payload.message
        )
