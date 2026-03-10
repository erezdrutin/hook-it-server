from pydantic import BaseModel, Field, model_validator

from services.hook_core.integrations.common.models import UserModel


class MicrosoftEntraUserParams(BaseModel):
    select: list[str] | None = Field(
        default=[
            "id",
            "displayName",
            "userPrincipalName",
            "mail",
            "mobilePhone",
            "businessPhones",
            "jobTitle",
            "department",
            "photo",
        ]
    )
    top: int | None = Field(default=999, gt=0, le=999)

    def to_query_params(self) -> dict:
        result = {}
        if self.select:
            result["$select"] = ",".join(self.select)
        if self.top:
            result["$top"] = self.top
        return result


class MicrosoftEntraIdUsersParams(BaseModel):
    connection_id: str
    top: int | None = Field(default=999, gt=0, le=999)
    select: str | None = None


class MicrosoftEntraValidateRequest(BaseModel):
    connection_id: str


class MicrosoftEntraIdUser(UserModel):
    @model_validator(mode="before")
    @classmethod
    def transform_data(cls, data: dict) -> dict:
        phone_numbers = []
        if data.get("mobilePhone"):
            phone_numbers.append(data.get("mobilePhone"))
        if data.get("businessPhones"):
            phone_numbers.extend(data.get("businessPhones", []))
        phone_numbers = [p for p in phone_numbers if p]

        return {
            "id": data.get("id", ""),
            "full_name": data.get("displayName", ""),
            "email": data.get("mail") or data.get("userPrincipalName", ""),
            "active": not data.get("accountEnabled", False),
            "phone": phone_numbers[0] if phone_numbers else None,
            "department": data.get("department"),
            "image_url": data.get("photo", {}).get("@odata.mediaContentType")
            if isinstance(data.get("photo"), dict)
            else None,
            "tags": list(filter(None, [data.get("jobTitle", "")])),
        }


class MicrosoftEntraResponse(BaseModel):
    users: list[MicrosoftEntraIdUser]
    next_link: str | None = None

    @model_validator(mode="before")
    @classmethod
    def transform_data(cls, data: dict) -> dict:
        return {"users": data.get("value", []), "next_link": data.get("@odata.nextLink")}
