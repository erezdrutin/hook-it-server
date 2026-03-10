from __future__ import annotations

from typing import TYPE_CHECKING

from common.core_entity.router import AbstractEntityRouter
from services.hook_core.entities.locations.handler import LocationHandler
from services.hook_core.entities.locations.models import LocationCreate, LocationResponse, LocationUpdate

if TYPE_CHECKING:
    from common.async_sqlalchemy_client.client import DatabaseClient


class LocationEntityRouter(AbstractEntityRouter):
    create_model = LocationCreate
    update_model = LocationUpdate
    response_model = LocationResponse

    def create_handler(self, db_client: DatabaseClient) -> LocationHandler:
        return LocationHandler(db_client=db_client)


_entity_router = LocationEntityRouter()
router = _entity_router.router
init_handler = _entity_router.init_handler
get_handler = _entity_router.get_handler
