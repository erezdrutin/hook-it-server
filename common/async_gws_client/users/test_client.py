"""Tests for GWSUsersClient."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from common.async_gws_client.users.client import GWSUsersClient
from common.async_gws_client.users.models import GoogleUserParams, GoogleWorkspaceUser

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _raw_user(user_id: str, name: str, email: str, suspended: bool = False) -> dict:
    return {"id": user_id, "name": {"fullName": name}, "primaryEmail": email, "suspended": suspended}


def _make_client() -> GWSUsersClient:
    nango = MagicMock()
    nango.get_access_token = AsyncMock(return_value="fake-token")
    return GWSUsersClient(nango_client=nango)


# ---------------------------------------------------------------------------
# GoogleWorkspaceUser model transform tests (moved from test_google_workspace)
# ---------------------------------------------------------------------------


class TestGoogleWorkspaceUserModel:
    def test_transform_basic_user(self):
        raw = {"id": "123", "name": {"fullName": "John Doe"}, "primaryEmail": "john@example.com", "suspended": False}
        user = GoogleWorkspaceUser.model_validate(raw)
        assert user.id == "123"
        assert user.full_name == "John Doe"
        assert user.email == "john@example.com"
        assert user.active is True
        assert user.tags == []

    def test_transform_admin_user(self):
        raw = {
            "id": "456",
            "name": {"givenName": "Jane", "familyName": "Smith"},
            "primaryEmail": "jane@example.com",
            "suspended": False,
            "isAdmin": True,
            "isSuperAdmin": True,
        }
        user = GoogleWorkspaceUser.model_validate(raw)
        assert user.full_name == "Jane Smith"
        assert "Google Workspace Admin" in user.tags
        assert "Google Workspace Super Admin" in user.tags

    def test_transform_suspended_user(self):
        raw = {
            "id": "789",
            "name": {"fullName": "Suspended User"},
            "primaryEmail": "suspended@example.com",
            "suspended": True,
        }
        user = GoogleWorkspaceUser.model_validate(raw)
        assert user.active is False

    def test_transform_with_phones(self):
        raw = {
            "id": "101",
            "name": {"fullName": "Phone User"},
            "primaryEmail": "phone@example.com",
            "phones": [{"value": "+1234567890"}, {"value": "+0987654321"}],
        }
        user = GoogleWorkspaceUser.model_validate(raw)
        assert user.phone == "+1234567890"

    def test_transform_with_department(self):
        raw = {
            "id": "102",
            "name": {"fullName": "Dept User"},
            "primaryEmail": "dept@example.com",
            "orgUnitPath": "/Engineering/Backend",
        }
        user = GoogleWorkspaceUser.model_validate(raw)
        assert user.department == "Engineering/Backend"


# ---------------------------------------------------------------------------
# GWSUsersClient tests
# ---------------------------------------------------------------------------


class TestGWSUsersClient:
    @pytest.mark.asyncio
    async def test_get_users_single_page(self):
        client = _make_client()
        raw_users = [_raw_user("1", "Test User", "test@example.com")]

        mock_resp = AsyncMock()
        mock_resp.__aenter__ = AsyncMock(return_value=mock_resp)
        mock_resp.__aexit__ = AsyncMock(return_value=False)
        mock_resp.raise_for_status = MagicMock()
        mock_resp.json = AsyncMock(return_value={"users": raw_users})

        mock_session = MagicMock()
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=False)
        mock_session.get = MagicMock(return_value=mock_resp)

        with patch("common.async_gws_client.users.client.aiohttp.ClientSession", return_value=mock_session):
            users = await client.get_users("conn-1", GoogleUserParams())

        assert len(users) == 1
        assert isinstance(users[0], GoogleWorkspaceUser)
        assert users[0].full_name == "Test User"
        assert users[0].email == "test@example.com"

    @pytest.mark.asyncio
    async def test_get_users_paginates(self):
        client = _make_client()
        page1_users = [_raw_user("1", "User One", "one@example.com")]
        page2_users = [_raw_user("2", "User Two", "two@example.com")]

        responses = [{"users": page1_users, "nextPageToken": "token123"}, {"users": page2_users}]
        call_count = 0

        async def mock_json():
            nonlocal call_count
            result = responses[call_count]
            call_count += 1
            return result

        mock_resp = AsyncMock()
        mock_resp.__aenter__ = AsyncMock(return_value=mock_resp)
        mock_resp.__aexit__ = AsyncMock(return_value=False)
        mock_resp.raise_for_status = MagicMock()
        mock_resp.json = mock_json

        mock_session = MagicMock()
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=False)
        mock_session.get = MagicMock(return_value=mock_resp)

        with patch("common.async_gws_client.users.client.aiohttp.ClientSession", return_value=mock_session):
            users = await client.get_users("conn-1", GoogleUserParams())

        assert len(users) == 2
        assert users[0].full_name == "User One"
        assert users[1].full_name == "User Two"

    @pytest.mark.asyncio
    async def test_get_user(self):
        client = _make_client()
        raw = _raw_user("42", "Single User", "single@example.com")

        mock_resp = AsyncMock()
        mock_resp.__aenter__ = AsyncMock(return_value=mock_resp)
        mock_resp.__aexit__ = AsyncMock(return_value=False)
        mock_resp.raise_for_status = MagicMock()
        mock_resp.json = AsyncMock(return_value=raw)

        mock_session = MagicMock()
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=False)
        mock_session.get = MagicMock(return_value=mock_resp)

        with patch("common.async_gws_client.users.client.aiohttp.ClientSession", return_value=mock_session):
            user = await client.get_user("conn-1", "42")

        assert isinstance(user, GoogleWorkspaceUser)
        assert user.id == "42"
        assert user.full_name == "Single User"
        assert user.email == "single@example.com"
