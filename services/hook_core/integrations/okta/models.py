from pydantic import BaseModel

from common.async_okta_client.models import OktaUser
from services.hook_core.integrations.common.models import UserModel

OKTA_TAG = "synced from okta"


class OktaNormalizedUser(UserModel):
    """Okta user normalized to the common UserModel."""

    @staticmethod
    def from_okta_user(user: OktaUser) -> "OktaNormalizedUser":
        p = user.profile
        parts = [p.first_name or "", p.last_name or ""]
        full_name = p.display_name or " ".join(pt for pt in parts if pt) or user.id
        phone = p.mobile_phone or p.primary_phone

        return OktaNormalizedUser(
            id=user.id,
            email=p.email.lower() if p.email else "",
            full_name=full_name,
            active=user.status == "ACTIVE",
            phone=phone,
            department=p.department,
            tags=[OKTA_TAG],
        )


class ValidateConnectionRequest(BaseModel):
    domain: str
    api_token: str
