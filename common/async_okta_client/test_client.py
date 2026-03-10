"""Tests for AsyncOktaClient models and client logic."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from common.async_http_client.models import SessionObjectModel
from common.async_http_client.session import SessionManager
from common.async_okta_client.client import AsyncOktaClient
from common.async_okta_client.exceptions import AsyncOktaClientException
from common.async_okta_client.models import OktaUser, OktaUserProfile

TEST_SESSION = SessionObjectModel(session_id="test-okta")


class TestOktaModels:
    def test_user_profile_remap(self):
        profile = OktaUserProfile.model_validate(
            {
                "firstName": "John",
                "lastName": "Doe",
                "email": "john@example.com",
                "mobilePhone": "+1234",
                "department": "Engineering",
            }
        )
        assert profile.first_name == "John"
        assert profile.last_name == "Doe"
        assert profile.mobile_phone == "+1234"

    def test_user_profile_display_name(self):
        profile = OktaUserProfile.model_validate({"displayName": "Custom Name", "email": "user@test.com"})
        assert profile.display_name == "Custom Name"

    def test_user_model(self):
        user = OktaUser.model_validate(
            {"id": "u1", "status": "ACTIVE", "profile": {"firstName": "Jane", "email": "jane@test.com"}}
        )
        assert user.id == "u1"
        assert user.status == "ACTIVE"
        assert user.profile.first_name == "Jane"


class TestAsyncOktaClient:
    def test_base_url_plain_domain(self):
        client = AsyncOktaClient(domain="test.okta.com", api_token="tok", session_object=TEST_SESSION)
        assert client._base_url == "https://test.okta.com/api/v1"

    def test_base_url_full_url(self):
        client = AsyncOktaClient(domain="https://test.okta.com", api_token="tok", session_object=TEST_SESSION)
        assert client._base_url == "https://test.okta.com/api/v1"

    def test_base_url_trailing_slash(self):
        client = AsyncOktaClient(domain="test.okta.com/", api_token="tok", session_object=TEST_SESSION)
        assert client._base_url == "https://test.okta.com/api/v1"

    def test_auth_headers(self):
        client = AsyncOktaClient(domain="test.okta.com", api_token="my-token", session_object=TEST_SESSION)
        headers = client._auth_headers()
        assert headers["Authorization"] == "SSWS my-token"

    def test_extract_after_cursor_with_next(self):
        link = '<https://test.okta.com/api/v1/users?after=abc123&limit=200>; rel="next"'
        assert AsyncOktaClient._extract_after_cursor(link) == "abc123"

    def test_extract_after_cursor_no_next(self):
        link = '<https://test.okta.com/api/v1/users?limit=200>; rel="self"'
        assert AsyncOktaClient._extract_after_cursor(link) is None

    def test_extract_after_cursor_none(self):
        assert AsyncOktaClient._extract_after_cursor(None) is None

    def test_extract_after_cursor_multiple_links(self):
        link = (
            '<https://test.okta.com/api/v1/users?limit=200>; rel="self", '
            '<https://test.okta.com/api/v1/users?after=xyz789&limit=200>; rel="next"'
        )
        assert AsyncOktaClient._extract_after_cursor(link) == "xyz789"

    @pytest.mark.asyncio
    async def test_get_all_users_single_page(self):
        client = AsyncOktaClient(domain="test.okta.com", api_token="tok", session_object=TEST_SESSION)

        mock_resp = MagicMock()
        mock_resp.raise_for_status = MagicMock()
        mock_resp.json = AsyncMock(return_value=[{"id": "u1", "status": "ACTIVE", "profile": {"email": "a@b.com"}}])
        mock_resp.headers = {"Link": '<https://test.okta.com/api/v1/users>; rel="self"'}
        mock_resp.__aenter__ = AsyncMock(return_value=mock_resp)
        mock_resp.__aexit__ = AsyncMock(return_value=False)

        mock_session = MagicMock()
        mock_session.get = MagicMock(return_value=mock_resp)

        with patch.object(SessionManager, "get_or_create_client_session", return_value=mock_session):
            result = await client.get_all_users()
            assert len(result) == 1
            assert result[0]["id"] == "u1"

    @pytest.mark.asyncio
    async def test_get_all_users_error(self):
        client = AsyncOktaClient(domain="test.okta.com", api_token="tok", session_object=TEST_SESSION)

        mock_session = MagicMock()
        mock_session.get = MagicMock(side_effect=ConnectionError("refused"))

        with patch.object(SessionManager, "get_or_create_client_session", return_value=mock_session):
            with pytest.raises(AsyncOktaClientException) as exc_info:
                await client.get_all_users()
            assert "Failed to fetch users" in str(exc_info.value)
            assert exc_info.value.status_code == 502

    @pytest.mark.asyncio
    async def test_validate_connection_success(self):
        client = AsyncOktaClient(domain="test.okta.com", api_token="tok", session_object=TEST_SESSION)

        mock_resp = MagicMock()
        mock_resp.raise_for_status = MagicMock()
        mock_resp.__aenter__ = AsyncMock(return_value=mock_resp)
        mock_resp.__aexit__ = AsyncMock(return_value=False)

        mock_session = MagicMock()
        mock_session.get = MagicMock(return_value=mock_resp)

        with patch.object(SessionManager, "get_or_create_client_session", return_value=mock_session):
            result = await client.validate_connection()
            assert result is True

    @pytest.mark.asyncio
    async def test_validate_connection_error(self):
        client = AsyncOktaClient(domain="test.okta.com", api_token="tok", session_object=TEST_SESSION)

        mock_session = MagicMock()
        mock_session.get = MagicMock(side_effect=ConnectionError("refused"))

        with (
            patch.object(SessionManager, "get_or_create_client_session", return_value=mock_session),
            pytest.raises(AsyncOktaClientException),
        ):
            await client.validate_connection()
