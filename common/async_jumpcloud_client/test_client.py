"""Tests for AsyncJumpCloudClient models and client logic."""

from unittest.mock import AsyncMock, patch

import pytest

from common.async_http_client.models import SessionObjectModel
from common.async_jumpcloud_client.client import AsyncJumpCloudClient
from common.async_jumpcloud_client.exceptions import AsyncJumpCloudClientException
from common.async_jumpcloud_client.models import (
    JumpCloudHardwareInfo,
    JumpCloudSystem,
    JumpCloudSystemsData,
    JumpCloudUser,
)

TEST_SESSION = SessionObjectModel(session_id="test-jumpcloud")


class TestJumpCloudModels:
    def test_user_id_remap(self):
        user = JumpCloudUser.model_validate({"_id": "abc123", "username": "jdoe", "email": "jdoe@example.com"})
        assert user.id == "abc123"
        assert user.username == "jdoe"

    def test_user_phone_numbers_remap(self):
        user = JumpCloudUser.model_validate({"_id": "u1", "phoneNumbers": [{"number": "+1234", "type": "primary"}]})
        assert user.phone_numbers[0].number == "+1234"

    def test_system_field_remap(self):
        system = JumpCloudSystem.model_validate({"id": "s1", "displayName": "My Mac", "serialNumber": "SN123"})
        assert system.display_name == "My Mac"
        assert system.serial_number == "SN123"

    def test_hardware_info(self):
        hw = JumpCloudHardwareInfo(system_id="s1", hardware_model="MacBookPro18,1", hardware_vendor="Apple")
        assert hw.hardware_model == "MacBookPro18,1"

    def test_systems_data(self):
        data = JumpCloudSystemsData(systems=[{"id": "s1"}], hardware_map={"s1": {"system_id": "s1"}}, system_users={})
        assert len(data.systems) == 1


class TestAsyncJumpCloudClient:
    def test_auth_headers(self):
        client = AsyncJumpCloudClient(api_key="test-key", session_object=TEST_SESSION)
        headers = client._auth_headers()
        assert headers["x-api-key"] == "test-key"
        assert headers["Accept"] == "application/json"

    @pytest.mark.asyncio
    async def test_get_all_users(self):
        client = AsyncJumpCloudClient(api_key="test-key", session_object=TEST_SESSION)
        raw = [{"_id": "u1", "username": "jdoe", "email": "jdoe@test.com"}]

        with patch.object(client, "_request", new_callable=AsyncMock, return_value={"results": raw}):
            result = await client.get_all_users()
            assert len(result) == 1
            assert result[0]["_id"] == "u1"

    @pytest.mark.asyncio
    async def test_get_all_users_error(self):
        client = AsyncJumpCloudClient(api_key="test-key", session_object=TEST_SESSION)

        with patch.object(client, "_request", new_callable=AsyncMock, side_effect=ConnectionError("refused")):
            with pytest.raises(AsyncJumpCloudClientException) as exc_info:
                await client.get_all_users()
            assert "Failed to fetch users" in str(exc_info.value)
            assert exc_info.value.status_code == 502

    @pytest.mark.asyncio
    async def test_get_systems(self):
        client = AsyncJumpCloudClient(api_key="test-key", session_object=TEST_SESSION)

        call_count = 0

        async def mock_request(method, endpoint, **kwargs):
            nonlocal call_count
            call_count += 1
            if "systemusers" in endpoint and "v2" not in endpoint:
                return {"results": [{"_id": "u1", "email": "user@test.com"}]}
            if "systems" in endpoint and "v2" not in endpoint:
                return {"results": [{"id": "s1", "displayName": "MacBook"}]}
            if "system_info" in endpoint:
                return [{"system_id": "s1", "hardware_model": "MacBookPro18,1"}]
            if "/v2/systems/" in endpoint:
                return [{"paths": [[{"to": {"type": "user", "id": "u1"}}]]}]
            return {}

        with patch.object(client, "_request", side_effect=mock_request):
            result = await client.get_systems()
            assert isinstance(result, JumpCloudSystemsData)
            assert len(result.systems) == 1
            assert "s1" in result.hardware_map
            assert "s1" in result.system_users

    @pytest.mark.asyncio
    async def test_get_systems_error(self):
        client = AsyncJumpCloudClient(api_key="test-key", session_object=TEST_SESSION)

        with patch.object(client, "_request", new_callable=AsyncMock, side_effect=ConnectionError("timeout")):
            with pytest.raises(AsyncJumpCloudClientException) as exc_info:
                await client.get_systems()
            assert "Failed to fetch systems" in str(exc_info.value)
