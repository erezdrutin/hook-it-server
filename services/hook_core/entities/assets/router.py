from __future__ import annotations

from typing import TYPE_CHECKING

from common.core_entity.router import AbstractEntityRouter
from services.hook_core.entities.assets.handler import AssetHandler
from services.hook_core.entities.assets.models import AssetCreate, AssetResponse, AssetUpdate

if TYPE_CHECKING:
    from common.async_sqlalchemy_client.client import DatabaseClient


class AssetEntityRouter(AbstractEntityRouter):
    create_model = AssetCreate
    update_model = AssetUpdate
    response_model = AssetResponse

    def create_handler(self, db_client: DatabaseClient) -> AssetHandler:
        return AssetHandler(db_client=db_client)


_entity_router = AssetEntityRouter()
router = _entity_router.router
init_handler = _entity_router.init_handler
get_handler = _entity_router.get_handler
