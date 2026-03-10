# NOTE: Do NOT add ``from __future__ import annotations`` to this module.
# FastAPI requires eagerly-evaluated type annotations for request body parsing,
# and the closure-based route registration pattern depends on this behaviour.

from common.async_sqlalchemy_client.client import DatabaseClient
from common.core_entity.router import AbstractEntityRouter
from services.hook_core.entities.storages.handler import StorageHandler
from services.hook_core.entities.storages.models import StorageCreate, StorageResponse, StorageUpdate


class StorageEntityRouter(AbstractEntityRouter):
    create_model = StorageCreate
    update_model = StorageUpdate
    response_model = StorageResponse

    def create_handler(self, db_client: DatabaseClient) -> StorageHandler:
        return StorageHandler(db_client=db_client)


_entity_router = StorageEntityRouter()
router = _entity_router.router
init_handler = _entity_router.init_handler
get_handler = _entity_router.get_handler
