from datetime import datetime

from pydantic import BaseModel, model_validator

from common.exceptions.models import CustomException
from services.hook_core.integrations.common.models import AssetModel, AssetResponse, AssetsResponse, ProductModel


class IntuneCredentials(BaseModel):
    nango_secret_key: str
    connection_id: str


class IntuneError(CustomException):
    def __init__(self, message: str, original_exception: Exception = None):
        super().__init__(
            message=message, status_code=502, error_code="INTUNE_ERROR", original_exception=original_exception
        )


class IntuneDevice(BaseModel):
    id: str
    model: str
    manufacturer: str
    operatingSystem: str
    osVersion: str
    serialNumber: str
    userPrincipalName: str | None = None
    userDisplayName: str | None = None
    enrolledDateTime: str | None = None
    lastSyncDateTime: str | None = None
    azureADRegistered: bool = False


class IntuneDeviceResponse(BaseModel):
    value: IntuneDevice | list[IntuneDevice]


class IntuneProductModel(ProductModel):
    @model_validator(mode="before")
    @classmethod
    def transform_data(cls, data: dict) -> dict:
        device = IntuneDevice.model_validate(data)

        tags = []
        if device.osVersion:
            tags.append(f"OS Version: {device.osVersion}")

        return {
            "id": device.id,
            "name": device.model,
            "description": f"{device.manufacturer} {device.operatingSystem} - {device.model}".strip(),
            "brand": device.manufacturer,
            "platform": device.operatingSystem,
            "tags": tags,
        }


_CONST_SITE = "intune-synced"


class IntuneAssetModel(AssetModel):
    @model_validator(mode="before")
    @classmethod
    def transform_data(cls, data: dict) -> dict:
        device = IntuneDevice.model_validate(data)

        tags = []
        if device.osVersion:
            tags.append(f"OS Version: {device.osVersion}")
        if device.azureADRegistered:
            tags.append("AD Registered")

        has_user = bool(device.userDisplayName)

        checkin_date: datetime | None = None
        checkout_date: datetime | None = None

        if has_user and device.enrolledDateTime:
            checkout_date = datetime.fromisoformat(device.enrolledDateTime.rstrip("Z"))
        elif not has_user and device.lastSyncDateTime:
            checkin_date = datetime.fromisoformat(device.lastSyncDateTime.rstrip("Z"))

        return {
            "id": device.id,
            "serial": device.serialNumber,
            "product_ref": device.id,
            "site_ref": None if has_user else _CONST_SITE,
            "location_ref": None,
            "user_ref": device.userPrincipalName.lower() if has_user and device.userPrincipalName else None,
            "storage_ref": _CONST_SITE if not has_user else None,
            "checkin_date": checkin_date,
            "checkout_date": checkout_date,
            "created_at": (
                datetime.fromisoformat(device.enrolledDateTime.rstrip("Z")) if device.enrolledDateTime else None
            ),
            "tags": tags,
            "status": "custody" if has_user else "storage",
        }


class IntuneAssetsResponse(AssetsResponse):
    assets: list[IntuneAssetModel]
    products: list[IntuneProductModel]


class IntuneAssetResponse(AssetResponse):
    asset: IntuneAssetModel
    product: IntuneProductModel
