"""Sanity tests for JumpCloud integration."""

from unittest.mock import AsyncMock, patch

import pytest

from common.async_jumpcloud_client.models import (
    JumpCloudHardwareInfo,
    JumpCloudNormalizedSystem,
    JumpCloudSystem,
    JumpCloudUser,
)
from services.hook_core.integrations.common.models import AssetsResponse
from services.hook_core.integrations.jumpcloud.models import JumpCloudNormalizedUser
from services.hook_core.integrations.jumpcloud.provider import JumpCloudProvider


class TestJumpCloudNormalizedSystem:
    def test_from_raw_with_user(self):
        system = JumpCloudSystem(id="s1", serial_number="SN1", display_name="MacBook", os="macOS")
        hw = JumpCloudHardwareInfo(system_id="s1", hardware_model="MacBookPro18,1", hardware_vendor="Apple")
        user = JumpCloudUser(id="u1", email="user@test.com")
        normalized = JumpCloudNormalizedSystem.from_raw(system, hw, user)
        assert normalized.id == "s1"
        assert normalized.serial == "SN1"
        assert normalized.status == "custody"
        assert normalized.has_user is True
        assert normalized.user_email == "user@test.com"
        assert normalized.model_id == "MacBookPro18,1"
        assert normalized.brand == "Apple"

    def test_from_raw_without_user(self):
        system = JumpCloudSystem(id="s1", serial_number="SN2", display_name="PC")
        normalized = JumpCloudNormalizedSystem.from_raw(system, None, None)
        assert normalized.status == "storage"
        assert normalized.has_user is False
        assert normalized.user_email is None
        assert normalized.checkin_date is not None

    def test_from_raw_no_hardware_falls_back_to_display_name(self):
        system = JumpCloudSystem(id="s1", display_name="My PC")
        normalized = JumpCloudNormalizedSystem.from_raw(system, None, None)
        assert normalized.model_id == "My PC"
        assert normalized.brand == ""


class TestJumpCloudNormalizedUser:
    def test_normalized_user(self):
        user = JumpCloudUser(
            id="u1",
            firstname="John",
            lastname="Doe",
            email="john@example.com",
            department="Engineering",
            suspended=False,
        )
        normalized = JumpCloudNormalizedUser.from_jumpcloud_user(user)
        assert normalized.full_name == "John Doe"
        assert normalized.email == "john@example.com"
        assert normalized.active is True
        assert normalized.department == "Engineering"
        assert "synced from jumpcloud" in normalized.tags

    def test_normalized_user_suspended(self):
        user = JumpCloudUser(id="u2", email="suspended@test.com", suspended=True)
        normalized = JumpCloudNormalizedUser.from_jumpcloud_user(user)
        assert normalized.active is False


class TestJumpCloudProvider:
    @pytest.mark.asyncio
    async def test_get_users(self):
        provider = JumpCloudProvider(api_key="test-key")

        raw_users = [
            {"_id": "u1", "username": "jdoe", "email": "jdoe@example.com", "firstname": "Jane", "lastname": "Doe"}
        ]

        with patch.object(provider.client, "get_all_users", new_callable=AsyncMock, return_value=raw_users):
            result = await provider.get_users()
            assert len(result) == 1
            assert result[0].full_name == "Jane Doe"
            assert result[0].email == "jdoe@example.com"

    @pytest.mark.asyncio
    async def test_get_assets(self):
        provider = JumpCloudProvider(api_key="test-key")

        mock_systems = [
            JumpCloudNormalizedSystem(
                id="s1",
                serial="SN1",
                user_email="user@test.com",
                has_user=True,
                status="custody",
                tags=[],
                checkin_date=None,
                checkout_date=None,
                created_at=None,
                model_id="MacBookPro18,1",
                model_name="MacBookPro18,1",
                brand="Apple",
                model_description="Apple macOS - MacBookPro18,1",
                model_tags=["synced from jumpcloud"],
            )
        ]

        with patch.object(provider.client, "get_normalized_systems", new_callable=AsyncMock, return_value=mock_systems):
            result = await provider.get_assets()
            assert isinstance(result, AssetsResponse)
            assert len(result.assets) == 1
            assert result.assets[0].serial == "SN1"
            assert result.assets[0].status == "custody"
            assert result.assets[0].user_ref == "user@test.com"
            assert result.assets[0].source == "jumpcloud"
            assert result.assets[0].site_ref is None  # custody: no site_ref
            assert len(result.products) == 1

    @pytest.mark.asyncio
    async def test_get_asset_not_found(self):
        provider = JumpCloudProvider(api_key="test-key")

        with patch.object(provider.client, "get_normalized_systems", new_callable=AsyncMock, return_value=[]):
            result = await provider.get_asset("nonexistent")
            assert result is None
