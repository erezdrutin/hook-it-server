from typing import Annotated

from fastapi import APIRouter, Query, Request
from fastapi_utils.cbv import cbv

from common.nango_client.client import NangoClient
from services.hook_core.integrations.common.models import UserModel, ValidateResponse
from services.hook_core.integrations.microsoft_entra_id.models import (
    MicrosoftEntraIdUsersParams,
    MicrosoftEntraUserParams,
    MicrosoftEntraValidateRequest,
)
from services.hook_core.integrations.microsoft_entra_id.provider import MicrosoftEntraProvider

router = APIRouter()


@cbv(router)
class MicrosoftEntraView:
    @router.get("/users")
    async def get_users(
        self, request: Request, params: Annotated[MicrosoftEntraIdUsersParams, Query()]
    ) -> list[UserModel]:
        provider = MicrosoftEntraProvider(nango_secret_key=request.app.settings.nango_secret_key)
        user_params = MicrosoftEntraUserParams(
            top=params.top, select=params.select.split(",") if params.select else None
        )
        return await provider.get_users(connection_id=params.connection_id, params=user_params)

    @router.get("/users/{user_id}")
    async def get_user(self, request: Request, user_id: str, connection_id: str) -> UserModel:
        provider = MicrosoftEntraProvider(nango_secret_key=request.app.settings.nango_secret_key)
        return await provider.get_user(connection_id=connection_id, user_id=user_id)

    @router.post("/validate")
    async def validate_connection(self, request: Request, body: MicrosoftEntraValidateRequest) -> ValidateResponse:
        nango = NangoClient(secret_key=request.app.settings.nango_secret_key)
        exists = await nango.connection_exists(body.connection_id, "microsoft-entra-id")
        if exists:
            return ValidateResponse(valid=True)
        return ValidateResponse(valid=False, error="No active Nango connection found for Microsoft Entra ID")
