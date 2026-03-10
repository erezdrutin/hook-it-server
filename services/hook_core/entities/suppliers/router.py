# NOTE: Do NOT add ``from __future__ import annotations`` to this module.
# FastAPI requires eagerly-evaluated type annotations for request body parsing,
# and the closure-based route registration pattern depends on this behaviour.

from common.async_sqlalchemy_client.client import DatabaseClient
from common.core_entity.router import AbstractEntityRouter
from services.hook_core.entities.suppliers.handler import SupplierHandler
from services.hook_core.entities.suppliers.models import SupplierCreate, SupplierResponse, SupplierUpdate


class SupplierEntityRouter(AbstractEntityRouter):
    create_model = SupplierCreate
    update_model = SupplierUpdate
    response_model = SupplierResponse

    def create_handler(self, db_client: DatabaseClient) -> SupplierHandler:
        return SupplierHandler(db_client=db_client)


_entity_router = SupplierEntityRouter()
router = _entity_router.router
init_handler = _entity_router.init_handler
get_handler = _entity_router.get_handler
