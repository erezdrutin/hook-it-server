from __future__ import annotations

from typing import TYPE_CHECKING

from common.core_entity.router import AbstractEntityRouter
from services.hook_core.entities.shipments.handler import ShipmentHandler
from services.hook_core.entities.shipments.models import ShipmentCreate, ShipmentResponse, ShipmentUpdate

if TYPE_CHECKING:
    from common.async_sqlalchemy_client.client import DatabaseClient


class ShipmentEntityRouter(AbstractEntityRouter):
    create_model = ShipmentCreate
    update_model = ShipmentUpdate
    response_model = ShipmentResponse

    def create_handler(self, db_client: DatabaseClient) -> ShipmentHandler:
        return ShipmentHandler(db_client=db_client)


_entity_router = ShipmentEntityRouter()
router = _entity_router.router
init_handler = _entity_router.init_handler
get_handler = _entity_router.get_handler
