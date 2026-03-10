"""Tests for AsyncSlackClient."""

from unittest.mock import AsyncMock, patch

import pytest

from common.async_http_client.models import SessionObjectModel
from common.async_slack_client.client import AsyncSlackClient
from common.async_slack_client.exceptions import AsyncSlackClientException
from common.async_slack_client.models import SlackMessagePayload, SlackMessageResponse

TEST_SESSION = SessionObjectModel(session_id="test-slack")


class TestSlackModels:
    def test_message_payload(self):
        payload = SlackMessagePayload(channel="#general", text="Hello")
        assert payload.channel == "#general"
        assert payload.blocks is None

    def test_message_payload_with_blocks(self):
        payload = SlackMessagePayload(
            channel="#general",
            text="Fallback",
            blocks=[{"type": "section", "text": {"type": "mrkdwn", "text": "Hello"}}],
        )
        assert len(payload.blocks) == 1

    def test_message_response(self):
        resp = SlackMessageResponse(ok=True, ts="123.456", channel="C123")
        assert resp.ok is True
        assert resp.ts == "123.456"

    def test_message_response_error(self):
        resp = SlackMessageResponse(ok=False, error="channel_not_found")
        assert resp.ok is False
        assert resp.error == "channel_not_found"


class TestAsyncSlackClient:
    def test_auth_headers(self):
        client = AsyncSlackClient(token="xoxb-test", session_object=TEST_SESSION)
        headers = client._auth_headers()
        assert headers["Authorization"] == "Bearer xoxb-test"

    @pytest.mark.asyncio
    async def test_post_message_success(self):
        client = AsyncSlackClient(token="xoxb-test", session_object=TEST_SESSION)

        with patch.object(
            client._http,
            "make_request",
            new_callable=AsyncMock,
            return_value={"ok": True, "ts": "123.456", "channel": "C123"},
        ):
            result = await client.post_message({"channel": "#general", "text": "Hello"})
            assert isinstance(result, SlackMessageResponse)
            assert result.ok is True
            assert result.ts == "123.456"

    @pytest.mark.asyncio
    async def test_post_message_slack_error(self):
        client = AsyncSlackClient(token="xoxb-test", session_object=TEST_SESSION)

        with patch.object(
            client._http,
            "make_request",
            new_callable=AsyncMock,
            return_value={"ok": False, "error": "channel_not_found"},
        ):
            with pytest.raises(AsyncSlackClientException) as exc_info:
                await client.post_message({"channel": "bad", "text": "Hi"})
            assert "channel_not_found" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_post_message_http_error(self):
        client = AsyncSlackClient(token="xoxb-test", session_object=TEST_SESSION)

        with patch.object(client._http, "make_request", new_callable=AsyncMock, side_effect=ConnectionError("refused")):
            with pytest.raises(AsyncSlackClientException) as exc_info:
                await client.post_message({"channel": "#c", "text": "Hi"})
            assert "Failed to post message" in str(exc_info.value)
            assert exc_info.value.status_code == 502


class TestAsyncSlackClientException:
    def test_exception(self):
        err = AsyncSlackClientException("Slack API failed")
        assert err.status_code == 502
        assert err.error_code == "SLACK_ERROR"
