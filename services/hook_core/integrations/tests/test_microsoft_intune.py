"""Sanity tests for Microsoft Intune integration."""

import pytest

from services.hook_core.integrations.microsoft_intune.models import (
    IntuneAssetModel,
    IntuneCredentials,
    IntuneDevice,
    IntuneDeviceResponse,
    IntuneError,
    IntuneProductModel,
)
from services.hook_core.integrations.microsoft_intune.provider import IntuneAssetProvider


class TestIntuneDeviceModel:
    def test_parse_device(self):
        device = IntuneDevice(
            id="dev-1",
            model="Surface Pro",
            manufacturer="Microsoft",
            operatingSystem="Windows",
            osVersion="11.0",
            serialNumber="SN-INTUNE-1",
            userDisplayName="John Doe",
            userPrincipalName="john@example.com",
            enrolledDateTime="2024-01-15T10:00:00Z",
            azureADRegistered=True,
        )
        assert device.id == "dev-1"
        assert device.model == "Surface Pro"
        assert device.azureADRegistered is True


class TestIntuneProductModel:
    def test_transform(self):
        device_data = {
            "id": "dev-1",
            "model": "Surface Pro",
            "manufacturer": "Microsoft",
            "operatingSystem": "Windows",
            "osVersion": "11.0",
            "serialNumber": "SN1",
        }
        product = IntuneProductModel.model_validate(device_data)
        assert product.id == "dev-1"
        assert product.name == "Surface Pro"
        assert product.brand == "Microsoft"
        assert product.platform == "Windows"
        assert "OS Version: 11.0" in product.tags


class TestIntuneAssetModel:
    def test_transform_with_user(self):
        device_data = {
            "id": "dev-1",
            "model": "Surface Pro",
            "manufacturer": "Microsoft",
            "operatingSystem": "Windows",
            "osVersion": "11.0",
            "serialNumber": "SN1",
            "userDisplayName": "John",
            "userPrincipalName": "john@example.com",
            "enrolledDateTime": "2024-01-15T10:00:00",
            "azureADRegistered": True,
        }
        asset = IntuneAssetModel.model_validate(device_data)
        assert asset.status == "custody"
        assert asset.user_ref == "john@example.com"
        assert asset.storage_ref is None
        assert asset.checkout_date is not None
        assert "AD Registered" in asset.tags

    def test_transform_without_user(self):
        device_data = {
            "id": "dev-2",
            "model": "ThinkPad",
            "manufacturer": "Lenovo",
            "operatingSystem": "Windows",
            "osVersion": "10.0",
            "serialNumber": "SN2",
            "lastSyncDateTime": "2024-02-01T12:00:00",
        }
        asset = IntuneAssetModel.model_validate(device_data)
        assert asset.status == "storage"
        assert asset.user_ref is None
        assert asset.storage_ref == "intune-synced"
        assert asset.checkin_date is not None


class TestIntuneDeviceResponse:
    def test_parse_list_response(self):
        raw = {
            "value": [
                {
                    "id": "1",
                    "model": "M1",
                    "manufacturer": "X",
                    "operatingSystem": "Win",
                    "osVersion": "10",
                    "serialNumber": "S1",
                }
            ]
        }
        resp = IntuneDeviceResponse.model_validate(raw)
        assert isinstance(resp.value, list)
        assert len(resp.value) == 1

    def test_parse_single_response(self):
        raw = {
            "value": {
                "id": "1",
                "model": "M1",
                "manufacturer": "X",
                "operatingSystem": "Win",
                "osVersion": "10",
                "serialNumber": "S1",
            }
        }
        resp = IntuneDeviceResponse.model_validate(raw)
        assert isinstance(resp.value, IntuneDevice)


class TestIntuneProvider:
    @pytest.mark.asyncio
    async def test_get_assets_from_mock(self):
        provider = IntuneAssetProvider(credentials=IntuneCredentials(nango_secret_key="test", connection_id="conn-1"))
        result = await provider.get_assets()
        assert len(result.assets) >= 1
        assert len(result.products) >= 1
        assert result.assets[0].serial == "Serial Number value"

    @pytest.mark.asyncio
    async def test_get_asset_from_mock(self):
        provider = IntuneAssetProvider(credentials=IntuneCredentials(nango_secret_key="test", connection_id="conn-1"))
        result = await provider.get_asset("any-id")
        assert result.asset.id == "705c034c-034c-705c-4c03-5c704c035c70"
        assert result.product.name == "Model value"


class TestIntuneError:
    def test_error_inherits_custom_exception(self):
        err = IntuneError("test error")
        assert err.status_code == 502
        assert err.error_code == "INTUNE_ERROR"
        assert "test error" in str(err)
