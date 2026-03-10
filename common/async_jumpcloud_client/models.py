from datetime import datetime

from pydantic import BaseModel, model_validator

JUMPCLOUD_TAG = "synced from jumpcloud"


class JumpCloudPhoneNumber(BaseModel):
    number: str
    type: str | None = None


class JumpCloudUser(BaseModel):
    id: str
    username: str | None = None
    email: str | None = None
    firstname: str | None = None
    lastname: str | None = None
    phone_numbers: list[JumpCloudPhoneNumber] | None = None
    department: str | None = None
    suspended: bool | None = False

    @model_validator(mode="before")
    @classmethod
    def remap_fields(cls, data: dict) -> dict:
        if "_id" in data and "id" not in data:
            data["id"] = data.pop("_id")
        if "phoneNumbers" in data and "phone_numbers" not in data:
            data["phone_numbers"] = data.pop("phoneNumbers")
        return data


class JumpCloudSystem(BaseModel):
    id: str
    display_name: str | None = None
    serial_number: str | None = None
    os: str | None = None
    version: str | None = None
    processor: str | None = None
    active: bool | None = None
    created: str | None = None

    @model_validator(mode="before")
    @classmethod
    def remap_fields(cls, data: dict) -> dict:
        field_map = {"displayName": "display_name", "serialNumber": "serial_number"}
        for old, new in field_map.items():
            if old in data and new not in data:
                data[new] = data.pop(old)
        return data


class JumpCloudHardwareInfo(BaseModel):
    system_id: str
    hardware_model: str | None = None
    hardware_vendor: str | None = None


class JumpCloudSystemsData(BaseModel):
    """Aggregated response from multiple JumpCloud API calls."""

    systems: list[dict]
    hardware_map: dict[str, dict]
    system_users: dict[str, dict]


class JumpCloudNormalizedSystem(BaseModel):
    """A JumpCloud system fully normalized from JumpCloudSystem + hardware + user data.

    Providers consume this model to build the service-level AssetsResponse.
    """

    # Asset fields
    id: str
    serial: str | None
    user_email: str | None
    has_user: bool
    status: str
    tags: list[str]
    checkin_date: datetime | None
    checkout_date: datetime | None
    created_at: datetime | None

    # Product fields
    model_id: str
    model_name: str
    brand: str
    model_description: str
    model_tags: list[str]

    @staticmethod
    def from_raw(
        system: JumpCloudSystem, hw: JumpCloudHardwareInfo | None, user: JumpCloudUser | None
    ) -> "JumpCloudNormalizedSystem":
        has_user = bool(user and user.email)
        model_id = (hw.hardware_model if hw else None) or system.display_name or ""
        brand = (hw.hardware_vendor if hw else None) or ""

        created_at = datetime.fromisoformat(system.created.rstrip("Z")) if system.created else None

        tags = [
            JUMPCLOUD_TAG,
            f"Device Name: {system.display_name or ''}",
            f"OS: {system.os or ''} {system.version or ''}".strip(),
        ]
        if system.processor:
            tags.append(f"CPU: {system.processor}")

        return JumpCloudNormalizedSystem(
            id=system.id,
            serial=system.serial_number,
            user_email=user.email if has_user else None,
            has_user=has_user,
            status="custody" if has_user else "storage",
            tags=[t for t in tags if t],
            checkin_date=datetime.now() if not has_user else None,
            checkout_date=created_at if has_user else None,
            created_at=created_at,
            model_id=model_id,
            model_name=model_id,
            brand=brand,
            model_description=f"{brand} {system.os or ''} - {model_id}".strip(),
            model_tags=[JUMPCLOUD_TAG],
        )
