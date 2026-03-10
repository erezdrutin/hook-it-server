from datetime import datetime

from pydantic import BaseModel, model_validator


class GoogleUserParams(BaseModel):
    customer: str = "my_customer"
    updated_min: datetime | None = None


class GoogleWorkspaceUser(BaseModel):
    id: str
    full_name: str
    email: str
    active: bool = True
    phone: str | None = None
    department: str | None = None
    image_url: str | None = None
    tags: list[str] = []

    @model_validator(mode="before")
    @classmethod
    def transform_data(cls, data: dict) -> dict:
        phones = data.get("phones", [])
        phone_numbers = (
            [p.get("value") for p in phones if isinstance(p, dict) and p.get("value")]
            if isinstance(phones, list)
            else []
        )

        return {
            "id": data.get("id", ""),
            "full_name": (
                data.get("name", {}).get("fullName")
                or f"{data.get('name', {}).get('givenName', '')} {data.get('name', {}).get('familyName', '')}"
            ).strip(),
            "email": data.get("primaryEmail", ""),
            "active": not data.get("suspended", False),
            "phone": phone_numbers[0] if phone_numbers else None,
            "department": data.get("orgUnitPath", "").strip("/"),
            "image_url": data.get("thumbnailPhotoUrl"),
            "tags": [
                tag
                for tag, enabled in {
                    "Google Workspace Admin": data.get("isAdmin", False),
                    "Google Workspace Super Admin": data.get("isSuperAdmin", False),
                    "Google Workspace Delegated Admin": data.get("isDelegatedAdmin", False),
                }.items()
                if enabled
            ],
        }


class GoogleWorkspaceResponse(BaseModel):
    users: list[GoogleWorkspaceUser]
    next_page_token: str | None = None
