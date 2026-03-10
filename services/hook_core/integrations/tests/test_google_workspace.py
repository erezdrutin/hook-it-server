"""Sanity tests for Google Workspace integration."""

from unittest.mock import AsyncMock, patch

import pytest

from common.async_gws_client.users.models import GoogleWorkspaceResponse, GoogleWorkspaceUser
from services.hook_core.integrations.google_workspace.users.provider import GoogleWorkspaceProvider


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


class TestGoogleWorkspaceResponse:
    def test_parse_response(self):
        raw_users = [
            {"id": "1", "name": {"fullName": "User One"}, "primaryEmail": "one@example.com"},
            {"id": "2", "name": {"fullName": "User Two"}, "primaryEmail": "two@example.com"},
        ]
        response = GoogleWorkspaceResponse(users=raw_users)
        assert len(response.users) == 2
        assert response.next_page_token is None


class TestGoogleWorkspaceProvider:
    @pytest.mark.asyncio
    async def test_get_users(self, mock_nango_token):
        provider = GoogleWorkspaceProvider(nango_secret_key="test-secret")

        mock_users = [
            GoogleWorkspaceUser.model_validate(
                {"id": "1", "name": {"fullName": "Test User"}, "primaryEmail": "test@example.com"}
            )
        ]

        with patch.object(provider._client, "get_users", new_callable=AsyncMock, return_value=mock_users):
            from common.async_gws_client.users.models import GoogleUserParams

            users = await provider.get_users(connection_id="conn-1", params=GoogleUserParams())
            assert len(users) == 1
            assert users[0].full_name == "Test User"
            assert users[0].email == "test@example.com"
