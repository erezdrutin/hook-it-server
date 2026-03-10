"""Sanity tests for Slack integration."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from common.async_http_client.client import AsyncHTTPClient
from common.async_http_client.session import SessionManager
from common.async_slack_client.exceptions import AsyncSlackClientException
from services.hook_core.integrations.slack.models import (
    AuthenticatedUserMessageRequest,
    ChannelMessageRequest,
    MessageRequest,
    RichMessageRequest,
    UserMessageRequest,
)
from services.hook_core.integrations.slack.provider import SlackNotificationProvider


class TestSlackModels:
    def test_message_request(self):
        req = MessageRequest(connection_id="conn-1", message="Hello")
        assert req.connection_id == "conn-1"
        assert req.message == "Hello"

    def test_channel_message_request(self):
        req = ChannelMessageRequest(connection_id="conn-1", message="Hello", channel="#general")
        assert req.channel == "#general"

    def test_user_message_request(self):
        req = UserMessageRequest(connection_id="conn-1", message="Hello", user_id="U123")
        assert req.user_id == "U123"


class TestSlackNotificationProvider:
    @pytest.mark.asyncio
    async def test_send_channel_message(self, mock_nango_token):
        provider = SlackNotificationProvider(nango_secret_key="test-secret")

        with (
            patch.object(SessionManager, "get_or_create_client_session", return_value=MagicMock()),
            patch.object(
                AsyncHTTPClient,
                "make_request",
                new_callable=AsyncMock,
                return_value={"ok": True, "ts": "123.456", "channel": "C123"},
            ),
        ):
            result = await provider.send_channel_message(connection_id="conn-1", channel="general", message="Hello")
            assert result.success is True
            assert result.message_id == "123.456"
            assert result.channel == "C123"

    @pytest.mark.asyncio
    async def test_channel_name_normalization(self, mock_nango_token):
        provider = SlackNotificationProvider(nango_secret_key="test-secret")

        with (
            patch.object(SessionManager, "get_or_create_client_session", return_value=MagicMock()),
            patch.object(
                AsyncHTTPClient,
                "make_request",
                new_callable=AsyncMock,
                return_value={"ok": True, "ts": "1", "channel": "C1"},
            ) as mock_request,
        ):
            await provider.send_channel_message(connection_id="conn-1", channel="##general", message="Hi")

            call_kwargs = mock_request.call_args.kwargs
            payload = call_kwargs.get("json", {})
            assert payload["channel"] == "#general"


class TestSlackNewModels:
    def test_rich_message_request(self):
        req = RichMessageRequest(
            connection_id="conn-1",
            channel="#general",
            text="Fallback text",
            blocks=[{"type": "section", "text": {"type": "mrkdwn", "text": "Hello"}}],
        )
        assert req.channel == "#general"
        assert len(req.blocks) == 1

    def test_authenticated_user_message_request(self):
        req = AuthenticatedUserMessageRequest(connection_id="conn-1", message="Hello me")
        assert req.connection_id == "conn-1"
        assert req.message == "Hello me"


class TestSlackRichMessage:
    @pytest.mark.asyncio
    async def test_send_rich_message(self, mock_nango_token):
        provider = SlackNotificationProvider(nango_secret_key="test-secret")

        with (
            patch.object(SessionManager, "get_or_create_client_session", return_value=MagicMock()),
            patch.object(
                AsyncHTTPClient,
                "make_request",
                new_callable=AsyncMock,
                return_value={"ok": True, "ts": "789.012", "channel": "C456"},
            ) as mock_request,
        ):
            result = await provider.send_rich_message(
                connection_id="conn-1", channel="#general", text="Fallback", blocks=[{"type": "section"}]
            )
            assert result.success is True
            assert result.message_id == "789.012"

            call_kwargs = mock_request.call_args.kwargs
            payload = call_kwargs.get("json", {})
            assert "blocks" in payload


class TestSlackAuthenticatedUserMessage:
    @pytest.mark.asyncio
    async def test_send_authenticated_user_message(self):
        provider = SlackNotificationProvider(nango_secret_key="test-secret")

        mock_conn_resp = MagicMock()
        mock_conn_resp.raise_for_status = MagicMock()
        mock_conn_resp.json = AsyncMock(
            return_value={"credentials": {"access_token": "xoxb-token", "raw": {"authed_user": {"id": "U999"}}}}
        )
        mock_conn_resp.__aenter__ = AsyncMock(return_value=mock_conn_resp)
        mock_conn_resp.__aexit__ = AsyncMock(return_value=False)

        mock_session = MagicMock()
        mock_session.get = MagicMock(return_value=mock_conn_resp)

        with (
            patch.object(SessionManager, "get_or_create_client_session", return_value=mock_session),
            patch.object(
                AsyncHTTPClient,
                "make_request",
                new_callable=AsyncMock,
                return_value={"ok": True, "ts": "111.222", "channel": "D999"},
            ) as mock_request,
        ):
            result = await provider.send_authenticated_user_message(connection_id="conn-1", message="Hello self")
            assert result.success is True
            assert result.channel == "D999"

            call_kwargs = mock_request.call_args.kwargs
            payload = call_kwargs.get("json", {})
            assert payload["channel"] == "U999"


class TestAsyncSlackClientException:
    def test_error_inherits_custom_exception(self):
        err = AsyncSlackClientException("Slack API failed")
        assert err.status_code == 502
        assert err.error_code == "SLACK_ERROR"
        assert "Slack API failed" in str(err)
