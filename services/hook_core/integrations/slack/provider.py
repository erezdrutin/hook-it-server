from typing import Any

from common.async_http_client.models import SessionObjectModel
from common.async_http_client.session import SessionManager
from common.async_slack_client.client import AsyncSlackClient
from common.async_slack_client.exceptions import AsyncSlackClientException
from common.nango_client.client import NangoClient
from services.hook_core.integrations.common.models import NotificationResponse
from services.hook_core.integrations.common.providers import NotificationProvider

NANGO_API_BASE_URL = "https://api.nango.dev"
SESSION_OBJECT = SessionObjectModel(session_id="slack")


class SlackNotificationProvider(NotificationProvider):
    PROVIDER_ID = "slack"

    def __init__(self, nango_secret_key: str):
        self.nango = NangoClient(secret_key=nango_secret_key)
        self._nango_secret_key = nango_secret_key

    @staticmethod
    def _to_notification_response(response) -> NotificationResponse:
        return NotificationResponse(success=True, message_id=response.ts, channel=response.channel)

    async def _send_message(self, connection_id: str, recipient: str, message: str) -> NotificationResponse:
        try:
            session = SessionManager.get_or_create_client_session(SESSION_OBJECT)
            token = await self.nango.get_access_token(session, connection_id, self.PROVIDER_ID)
            client = AsyncSlackClient(token=token, session_object=SESSION_OBJECT)
            response = await client.post_message({"channel": recipient, "text": message})
            return self._to_notification_response(response)
        except AsyncSlackClientException:
            raise
        except Exception as e:
            raise AsyncSlackClientException(f"Failed to send message: {e}", original_exception=e)

    async def send_channel_message(self, connection_id: str, channel: str, message: str) -> NotificationResponse:
        channel = f"#{channel.lstrip('#')}"
        return await self._send_message(connection_id, channel, message)

    async def send_user_message(self, connection_id: str, user_id: str, message: str) -> NotificationResponse:
        return await self._send_message(connection_id, user_id, message)

    async def send_rich_message(
        self, connection_id: str, channel: str, text: str, blocks: list[dict[str, Any]]
    ) -> NotificationResponse:
        try:
            session = SessionManager.get_or_create_client_session(SESSION_OBJECT)
            token = await self.nango.get_access_token(session, connection_id, self.PROVIDER_ID)
            client = AsyncSlackClient(token=token, session_object=SESSION_OBJECT)
            response = await client.post_message({"channel": channel, "text": text, "blocks": blocks})
            return self._to_notification_response(response)
        except AsyncSlackClientException:
            raise
        except Exception as e:
            raise AsyncSlackClientException(f"Failed to send rich message: {e}", original_exception=e)

    async def send_authenticated_user_message(self, connection_id: str, message: str) -> NotificationResponse:
        try:
            session = SessionManager.get_or_create_client_session(SESSION_OBJECT)
            async with session.get(
                f"{NANGO_API_BASE_URL}/connection/{connection_id}",
                params={"provider_config_key": self.PROVIDER_ID},
                headers={"Authorization": f"Bearer {self._nango_secret_key}"},
            ) as resp:
                resp.raise_for_status()
                conn_data = await resp.json()

            token = conn_data["credentials"]["access_token"]
            user_id = conn_data["credentials"]["raw"]["authed_user"]["id"]

            client = AsyncSlackClient(token=token, session_object=SESSION_OBJECT)
            response = await client.post_message({"channel": user_id, "text": message})
            return self._to_notification_response(response)
        except AsyncSlackClientException:
            raise
        except Exception as e:
            raise AsyncSlackClientException(f"Failed to send authenticated user message: {e}", original_exception=e)
