from pydantic import BaseModel


class GetGoogleWSUsersParams(BaseModel):
    connection_id: str


class GWSValidateRequest(BaseModel):
    connection_id: str
