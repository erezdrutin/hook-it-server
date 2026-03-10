from pydantic import BaseModel, model_validator


class OktaUserProfile(BaseModel):
    first_name: str | None = None
    last_name: str | None = None
    email: str | None = None
    mobile_phone: str | None = None
    primary_phone: str | None = None
    department: str | None = None
    display_name: str | None = None

    @model_validator(mode="before")
    @classmethod
    def remap_fields(cls, data: dict) -> dict:
        field_map = {
            "firstName": "first_name",
            "lastName": "last_name",
            "mobilePhone": "mobile_phone",
            "primaryPhone": "primary_phone",
            "displayName": "display_name",
        }
        for old, new in field_map.items():
            if old in data and new not in data:
                data[new] = data.pop(old)
        return data


class OktaUser(BaseModel):
    id: str
    status: str | None = None
    profile: OktaUserProfile
