"""Sanity tests for Okta integration."""

from unittest.mock import AsyncMock, patch

import pytest

from common.async_okta_client.exceptions import AsyncOktaClientException
from common.async_okta_client.models import OktaUser, OktaUserProfile
from services.hook_core.integrations.okta.models import OktaNormalizedUser, ValidateConnectionRequest
from services.hook_core.integrations.okta.provider import OktaProvider


class TestOktaNormalization:
    def test_normalized_user_active(self):
        user = OktaUser(
            id="u1",
            status="ACTIVE",
            profile=OktaUserProfile(first_name="Jane", last_name="Smith", email="jane@example.com", department="Sales"),
        )
        normalized = OktaNormalizedUser.from_okta_user(user)
        assert normalized.full_name == "Jane Smith"
        assert normalized.email == "jane@example.com"
        assert normalized.active is True
        assert normalized.department == "Sales"
        assert "synced from okta" in normalized.tags

    def test_normalized_user_suspended(self):
        user = OktaUser(id="u2", status="SUSPENDED", profile=OktaUserProfile(email="suspended@test.com"))
        normalized = OktaNormalizedUser.from_okta_user(user)
        assert normalized.active is False

    def test_normalized_user_display_name_fallback(self):
        user = OktaUser(
            id="u3", status="ACTIVE", profile=OktaUserProfile(email="user@test.com", display_name="Custom Name")
        )
        normalized = OktaNormalizedUser.from_okta_user(user)
        assert normalized.full_name == "Custom Name"

    def test_validate_connection_request(self):
        req = ValidateConnectionRequest(domain="test.okta.com", api_token="tok123")
        assert req.domain == "test.okta.com"


class TestOktaProvider:
    @pytest.mark.asyncio
    async def test_get_users(self):
        provider = OktaProvider(domain="test.okta.com", api_token="tok")

        raw_users = [
            {
                "id": "u1",
                "status": "ACTIVE",
                "profile": {"firstName": "John", "lastName": "Doe", "email": "john@example.com"},
            }
        ]

        with patch.object(provider.client, "get_all_users", new_callable=AsyncMock, return_value=raw_users):
            result = await provider.get_users()
            assert len(result) == 1
            assert result[0].full_name == "John Doe"
            assert result[0].active is True

    @pytest.mark.asyncio
    async def test_validate_connection_success(self):
        provider = OktaProvider(domain="test.okta.com", api_token="tok")

        with patch.object(provider.client, "validate_connection", new_callable=AsyncMock, return_value=True):
            result = await provider.validate_connection()
            assert result.valid is True
            assert result.error is None

    @pytest.mark.asyncio
    async def test_validate_connection_failure(self):
        provider = OktaProvider(domain="test.okta.com", api_token="tok")

        with patch.object(
            provider.client,
            "validate_connection",
            new_callable=AsyncMock,
            side_effect=AsyncOktaClientException("refused"),
        ):
            result = await provider.validate_connection()
            assert result.valid is False
            assert "refused" in result.error
