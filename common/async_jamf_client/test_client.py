"""Tests for AsyncJamfClient."""

from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch

import pytest

from common.async_http_client.models import SessionObjectModel
from common.async_jamf_client.client import AsyncJamfClient
from common.async_jamf_client.exceptions import AsyncJamfClientException
from common.async_jamf_client.models import JamfAuth, JamfCredentials

TEST_SESSION = SessionObjectModel(session_id="test-jamf")


@pytest.fixture
def credentials():
    return JamfCredentials(client_id="test-id", client_secret="test-secret", url="https://jamf.example.com")


class TestJamfModels:
    def test_credentials(self, credentials):
        assert credentials.client_id == "test-id"
        assert credentials.url == "https://jamf.example.com"

    def test_auth(self):
        auth = JamfAuth(access_token="tok123", expires_at=datetime.now() + timedelta(hours=1))
        assert auth.access_token == "tok123"


class TestAsyncJamfClient:
    def test_base_url_trailing_slash(self):
        creds = JamfCredentials(client_id="id", client_secret="sec", url="https://jamf.example.com/")
        client = AsyncJamfClient(credentials=creds, session_object=TEST_SESSION)
        assert client.base_url == "https://jamf.example.com"

    @pytest.mark.asyncio
    async def test_request_success(self, credentials):
        client = AsyncJamfClient(credentials=credentials, session_object=TEST_SESSION)
        client._auth = JamfAuth(access_token="tok", expires_at=datetime.now() + timedelta(hours=1))

        with patch.object(client._http, "make_request", new_callable=AsyncMock, return_value={"results": [{"id": 1}]}):
            result = await client.request("GET", "/api/v1/computers-inventory")
            assert result["results"][0]["id"] == 1

    @pytest.mark.asyncio
    async def test_request_auth_refresh(self, credentials):
        client = AsyncJamfClient(credentials=credentials, session_object=TEST_SESSION)

        call_count = 0

        async def side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return {"access_token": "new-tok", "expires_in": 3600}
            return {"ok": True}

        with patch.object(client._http, "make_request", side_effect=side_effect):
            result = await client.request("GET", "/api/v1/test")
            assert result["ok"] is True
            assert client._auth.access_token == "new-tok"

    @pytest.mark.asyncio
    async def test_request_error(self, credentials):
        client = AsyncJamfClient(credentials=credentials, session_object=TEST_SESSION)
        client._auth = JamfAuth(access_token="tok", expires_at=datetime.now() + timedelta(hours=1))

        with patch.object(client._http, "make_request", new_callable=AsyncMock, side_effect=ConnectionError("timeout")):
            with pytest.raises(AsyncJamfClientException) as exc_info:
                await client.request("GET", "/api/v1/test")
            assert "Jamf API request failed" in str(exc_info.value)
            assert exc_info.value.status_code == 502


class TestAsyncJamfClientException:
    def test_exception(self):
        err = AsyncJamfClientException("Jamf API failed")
        assert err.status_code == 502
        assert err.error_code == "JAMF_ERROR"
