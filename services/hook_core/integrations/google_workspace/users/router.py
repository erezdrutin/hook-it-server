from typing import Annotated

from fastapi import APIRouter, Query, Request
from fastapi_utils.cbv import cbv

from common.async_gws_client.users.models import GoogleUserParams
from common.nango_client.client import NangoClient
from services.hook_core.integrations.common.models import UserModel, ValidateResponse
from services.hook_core.integrations.google_workspace.users.models import GetGoogleWSUsersParams, GWSValidateRequest
from services.hook_core.integrations.google_workspace.users.provider import GoogleWorkspaceProvider

router = APIRouter()


@cbv(router)
class GoogleWorkspaceView:
    @router.get("/users")
    async def get_users(self, request: Request, params: Annotated[GetGoogleWSUsersParams, Query()]) -> list[UserModel]:
        provider = GoogleWorkspaceProvider(nango_secret_key=request.app.settings.nango_secret_key)
        return await provider.get_users(connection_id=params.connection_id, params=GoogleUserParams())

    @router.get("/users/{user_id}")
    async def get_user(self, request: Request, user_id: str, connection_id: str) -> UserModel:
        provider = GoogleWorkspaceProvider(nango_secret_key=request.app.settings.nango_secret_key)
        return await provider.get_user(connection_id=connection_id, user_id=user_id)

    @router.post("/validate")
    async def validate_connection(self, request: Request, body: GWSValidateRequest) -> ValidateResponse:
        nango = NangoClient(secret_key=request.app.settings.nango_secret_key)
        exists = await nango.connection_exists(body.connection_id, "google-workspace")
        if exists:
            return ValidateResponse(valid=True)
        return ValidateResponse(valid=False, error="No active Nango connection found for Google Workspace")
