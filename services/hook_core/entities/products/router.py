from __future__ import annotations

from typing import TYPE_CHECKING

from common.core_entity.router import AbstractEntityRouter
from services.hook_core.entities.products.handler import ProductHandler
from services.hook_core.entities.products.models import ProductCreate, ProductResponse, ProductUpdate

if TYPE_CHECKING:
    from common.async_sqlalchemy_client.client import DatabaseClient


class ProductEntityRouter(AbstractEntityRouter):
    create_model = ProductCreate
    update_model = ProductUpdate
    response_model = ProductResponse

    def create_handler(self, db_client: DatabaseClient) -> ProductHandler:
        return ProductHandler(db_client=db_client)


_entity_router = ProductEntityRouter()
router = _entity_router.router
init_handler = _entity_router.init_handler
get_handler = _entity_router.get_handler
