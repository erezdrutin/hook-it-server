import uuid

from pydantic import BaseModel


class AuthContext(BaseModel):
    organization_id: uuid.UUID
    claims: dict

    model_config = {"arbitrary_types_allowed": True}

    @property
    def user_id(self) -> str:
        sub = self.claims.get("claims", {}).get("sub")
        if not sub:
            raise ValueError("Missing 'sub' claim in JWT")
        return sub

    @property
    def email(self) -> str | None:
        return self.claims.get("claims", {}).get("email")
