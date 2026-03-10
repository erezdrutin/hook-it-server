from __future__ import annotations

from typing import TYPE_CHECKING

from common.core_entity.router import AbstractEntityRouter
from services.hook_core.entities.integrations.handler import IntegrationHandler
from services.hook_core.entities.integrations.models import IntegrationCreate, IntegrationResponse, IntegrationUpdate

if TYPE_CHECKING:
    from common.async_sqlalchemy_client.client import DatabaseClient


class IntegrationEntityRouter(AbstractEntityRouter):
    create_model = IntegrationCreate
    update_model = IntegrationUpdate
    response_model = IntegrationResponse

    def create_handler(self, db_client: DatabaseClient) -> IntegrationHandler:
        return IntegrationHandler(db_client=db_client)


_entity_router = IntegrationEntityRouter()
router = _entity_router.router
init_handler = _entity_router.init_handler
get_handler = _entity_router.get_handler
