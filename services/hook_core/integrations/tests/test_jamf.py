"""Sanity tests for Jamf integration."""

from unittest.mock import AsyncMock, patch

import pytest

from common.async_jamf_client.exceptions import AsyncJamfClientException
from common.async_jamf_client.models import JamfCredentials, JamfNormalizedComputer
from services.hook_core.integrations.common.models import AssetsResponse
from services.hook_core.integrations.jamf.provider import JamfProvider


class TestJamfNormalizedComputer:
    def test_transform_with_user(self):
        raw = {
            "id": 42,
            "general": {
                "lastEnrolledDate": "2024-01-15T10:00:00Z",
                "initialEntryDate": "2023-06-01",
                "site": {"name": "HQ"},
            },
            "hardware": {
                "serialNumber": "SN123",
                "modelIdentifier": "MacBookPro18,1",
                "model": "MacBook Pro",
                "make": "Apple",
            },
            "userAndLocation": {"realname": "John Doe", "email": "john@example.com", "room": "Room 42"},
            "operatingSystem": {"build": "23A344"},
        }
        computer = JamfNormalizedComputer.model_validate(raw)
        assert computer.id == "42"
        assert computer.serial == "SN123"
        assert computer.status == "custody"
        assert computer.has_user is True
        assert computer.user_email == "john@example.com"
        assert computer.user_name == "John Doe"
        assert computer.location == "Room 42"
        assert computer.site == "HQ"
        assert computer.model_id == "MacBookPro18,1"
        assert computer.brand == "Apple"
        assert computer.checkout_date is not None
        assert computer.checkin_date is None
        assert "OS Build: 23A344" in computer.tags

    def test_transform_without_user(self):
        raw = {
            "id": 43,
            "general": {"lastContactTime": "2024-02-01T12:00:00Z", "site": {"name": None}},
            "hardware": {"serialNumber": "SN456"},
            "userAndLocation": {},
            "operatingSystem": {},
        }
        computer = JamfNormalizedComputer.model_validate(raw)
        assert computer.status == "storage"
        assert computer.has_user is False
        assert computer.user_email is None
        assert computer.checkin_date is not None
        assert computer.checkout_date is None
        assert computer.site is None

    def test_null_platform(self):
        raw = {
            "id": 1,
            "general": {"platform": "null"},
            "hardware": {"modelIdentifier": "M1"},
            "userAndLocation": {},
            "operatingSystem": {},
        }
        computer = JamfNormalizedComputer.model_validate(raw)
        assert computer.platform is None


class TestJamfProvider:
    @pytest.mark.asyncio
    async def test_get_assets(self):
        creds = JamfCredentials(client_id="cid", client_secret="csecret", url="https://jamf.example.com")
        provider = JamfProvider(credentials=creds)

        mock_computers = [
            JamfNormalizedComputer.model_construct(
                id="1",
                serial="SN1",
                site=None,
                location=None,
                user_email="test@example.com",
                user_name="Test User",
                has_user=True,
                status="custody",
                tags=[],
                checkin_date=None,
                checkout_date=None,
                created_at=None,
                model_id="MacBookPro18,1",
                model_name="MacBook Pro",
                brand="Apple",
                platform="Mac",
                model_description="Apple Mac - MacBookPro18,1",
                model_tags=[],
            )
        ]

        with patch.object(provider.client, "get_computers", new_callable=AsyncMock, return_value=mock_computers):
            result = await provider.get_assets()
            assert isinstance(result, AssetsResponse)
            assert len(result.assets) == 1
            assert len(result.products) == 1
            assert result.assets[0].serial == "SN1"
            assert result.assets[0].status == "custody"
            assert result.assets[0].user_ref == "test@example.com"
            assert result.assets[0].source == "jamf"
            assert result.assets[0].site_ref is None  # custody: no site_ref

    @pytest.mark.asyncio
    async def test_get_assets_error_wrapping(self):
        creds = JamfCredentials(client_id="cid", client_secret="csecret", url="https://jamf.example.com")
        provider = JamfProvider(credentials=creds)

        with patch.object(
            provider.client, "get_computers", new_callable=AsyncMock, side_effect=ConnectionError("timeout")
        ):
            with pytest.raises(AsyncJamfClientException) as exc_info:
                await provider.get_assets()
            assert "Failed to fetch assets" in str(exc_info.value)
            assert exc_info.value.status_code == 502
