"""Tests for AsyncEntraClient."""

from unittest.mock import AsyncMock, patch

import pytest

from common.async_entra_client.client import AsyncEntraClient
from common.async_entra_client.exceptions import AsyncEntraClientException
from common.async_http_client.models import SessionObjectModel

TEST_SESSION = SessionObjectModel(session_id="test-entra")


class TestAsyncEntraClient:
    def test_auth_headers(self):
        client = AsyncEntraClient(token="test-token", session_object=TEST_SESSION)
        headers = client._auth_headers()
        assert headers["Authorization"] == "Bearer test-token"

    @pytest.mark.asyncio
    async def test_get_users(self):
        client = AsyncEntraClient(token="test-token", session_object=TEST_SESSION)
        expected = {"value": [{"id": "u1", "displayName": "John Doe", "mail": "john@test.com"}]}

        with patch.object(client._http, "make_request", new_callable=AsyncMock, return_value=expected):
            result = await client.get_users(params={"$top": 10})
            assert len(result["value"]) == 1
            assert result["value"][0]["displayName"] == "John Doe"

    @pytest.mark.asyncio
    async def test_get_user(self):
        client = AsyncEntraClient(token="test-token", session_object=TEST_SESSION)
        expected = {"id": "u1", "displayName": "John Doe"}

        with patch.object(client._http, "make_request", new_callable=AsyncMock, return_value=expected):
            result = await client.get_user("u1")
            assert result["id"] == "u1"

    @pytest.mark.asyncio
    async def test_get_users_error(self):
        client = AsyncEntraClient(token="test-token", session_object=TEST_SESSION)

        with patch.object(client._http, "make_request", new_callable=AsyncMock, side_effect=ConnectionError("refused")):
            with pytest.raises(AsyncEntraClientException) as exc_info:
                await client.get_users()
            assert "Failed to fetch users" in str(exc_info.value)
            assert exc_info.value.status_code == 502

    @pytest.mark.asyncio
    async def test_get_user_error(self):
        client = AsyncEntraClient(token="test-token", session_object=TEST_SESSION)

        with patch.object(client._http, "make_request", new_callable=AsyncMock, side_effect=ConnectionError("refused")):
            with pytest.raises(AsyncEntraClientException) as exc_info:
                await client.get_user("u1")
            assert "Failed to fetch user u1" in str(exc_info.value)


class TestAsyncEntraClientException:
    def test_exception(self):
        err = AsyncEntraClientException("Graph API failed")
        assert err.status_code == 502
        assert err.error_code == "ENTRA_ERROR"
