from pydantic import BaseModel

from common.async_jumpcloud_client.models import JUMPCLOUD_TAG, JumpCloudUser
from services.hook_core.integrations.common.models import UserModel


class JumpCloudValidateRequest(BaseModel):
    api_key: str


class JumpCloudNormalizedUser(UserModel):
    """JumpCloud user normalized to the common UserModel."""

    @staticmethod
    def from_jumpcloud_user(user: JumpCloudUser) -> "JumpCloudNormalizedUser":
        primary_phone = None
        if user.phone_numbers:
            primary = next((p for p in user.phone_numbers if p.type == "primary"), None)
            primary_phone = (primary or user.phone_numbers[0]).number if user.phone_numbers else None

        parts = [user.firstname or "", user.lastname or ""]
        full_name = " ".join(p for p in parts if p) or user.id

        return JumpCloudNormalizedUser(
            id=user.id,
            email=user.email.lower() if user.email else "",
            full_name=full_name,
            active=not (user.suspended or False),
            phone=primary_phone,
            department=user.department,
            tags=[JUMPCLOUD_TAG],
        )
