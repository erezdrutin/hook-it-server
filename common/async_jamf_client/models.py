from datetime import datetime

from pydantic import BaseModel, model_validator


class JamfCredentials(BaseModel):
    client_id: str
    client_secret: str
    url: str


class JamfAuth(BaseModel):
    access_token: str
    expires_at: datetime


class JamfNormalizedComputer(BaseModel):
    """A Jamf computer fully normalized from the raw inventory API response.

    Combines what was previously split across JAMFAssetModel and JAMFProductModel.
    Providers consume this model to build the service-level AssetsResponse.
    """

    # Asset fields
    id: str
    serial: str | None
    site: str | None
    location: str | None
    user_email: str | None
    user_name: str | None
    has_user: bool
    status: str
    tags: list[str]
    checkin_date: datetime | None
    checkout_date: datetime | None
    created_at: datetime | None

    # Product fields
    model_id: str
    model_name: str | None
    brand: str | None
    platform: str | None
    model_description: str | None
    model_tags: list[str]

    # Purchasing fields
    vendor: str | None = None

    @model_validator(mode="before")
    @classmethod
    def transform_data(cls, data: dict) -> dict:
        general = data.get("general", {})
        hardware = data.get("hardware", {})
        user_location = data.get("userAndLocation", {})
        operating_system = data.get("operatingSystem", {})
        purchasing = data.get("purchasing", {})

        user_name = user_location.get("realname")
        user_email = user_location.get("email")
        has_user = bool(user_name)

        checkin_date: datetime | None = None
        checkout_date: datetime | None = None
        last_contact = general.get("lastContactTime")
        last_enrolled = general.get("lastEnrolledDate")
        if has_user and last_enrolled:
            checkout_date = datetime.fromisoformat(last_enrolled)
        elif not has_user and last_contact:
            checkin_date = datetime.fromisoformat(last_contact)

        asset_tags = []
        if build := operating_system.get("build"):
            asset_tags.append(f"OS Build: {build}")
        if asset_tag := general.get("assetTag"):
            asset_tags.append(f"Asset Tag: {asset_tag}")

        site = general.get("site", {}).get("name")
        if site in ("None", "null", None):
            site = None

        model_id = hardware.get("modelIdentifier", "")
        brand = hardware.get("make") or ""
        platform = general.get("platform")
        if platform in ("null", None, ""):
            platform = None

        model_tags = [f"OS Build: {model_id}"] if model_id else []

        return {
            "id": str(data.get("id", "")),
            "serial": hardware.get("serialNumber"),
            "site": site,
            "location": user_location.get("room") or None,
            "user_email": user_email,
            "user_name": user_name,
            "has_user": has_user,
            "status": "custody" if has_user else "storage",
            "tags": asset_tags,
            "checkin_date": checkin_date,
            "checkout_date": checkout_date,
            "created_at": (
                datetime.strptime(general["initialEntryDate"], "%Y-%m-%d") if general.get("initialEntryDate") else None
            ),
            "model_id": model_id,
            "model_name": hardware.get("model", model_id) or None,
            "brand": brand or None,
            "platform": platform,
            "model_description": f"{brand} {platform or ''} - {model_id}".strip() or None,
            "model_tags": model_tags,
            "vendor": purchasing.get("vendor") or None,
        }
