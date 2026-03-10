from __future__ import annotations

from typing import TYPE_CHECKING

from common.core_entity.router import AbstractEntityRouter
from services.hook_core.entities.onboarding_templates.handler import TemplateHandler
from services.hook_core.entities.onboarding_templates.models import TemplateCreate, TemplateResponse, TemplateUpdate

if TYPE_CHECKING:
    from common.async_sqlalchemy_client.client import DatabaseClient


class TemplateEntityRouter(AbstractEntityRouter):
    create_model = TemplateCreate
    update_model = TemplateUpdate
    response_model = TemplateResponse

    def create_handler(self, db_client: DatabaseClient) -> TemplateHandler:
        return TemplateHandler(db_client=db_client)


_entity_router = TemplateEntityRouter()
router = _entity_router.router
init_handler = _entity_router.init_handler
get_handler = _entity_router.get_handler
