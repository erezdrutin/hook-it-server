from __future__ import annotations

from typing import TYPE_CHECKING

from common.core_entity.router import AbstractEntityRouter
from services.hook_core.entities.licenses.handler import LicenseHandler
from services.hook_core.entities.licenses.models import LicenseCreate, LicenseResponse, LicenseUpdate

if TYPE_CHECKING:
    from common.async_sqlalchemy_client.client import DatabaseClient


class LicenseEntityRouter(AbstractEntityRouter):
    create_model = LicenseCreate
    update_model = LicenseUpdate
    response_model = LicenseResponse

    def create_handler(self, db_client: DatabaseClient) -> LicenseHandler:
        return LicenseHandler(db_client=db_client)


_entity_router = LicenseEntityRouter()
router = _entity_router.router
init_handler = _entity_router.init_handler
get_handler = _entity_router.get_handler
