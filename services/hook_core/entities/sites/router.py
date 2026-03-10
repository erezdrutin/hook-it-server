# NOTE: Do NOT add ``from __future__ import annotations`` to this module.
# FastAPI requires eagerly-evaluated type annotations for request body parsing,
# and the closure-based route registration pattern depends on this behaviour.

from common.async_sqlalchemy_client.client import DatabaseClient
from common.core_entity.router import AbstractEntityRouter
from services.hook_core.entities.sites.handler import SiteHandler
from services.hook_core.entities.sites.models import SiteCreate, SiteResponse, SiteUpdate


class SiteEntityRouter(AbstractEntityRouter):
    create_model = SiteCreate
    update_model = SiteUpdate
    response_model = SiteResponse

    def create_handler(self, db_client: DatabaseClient) -> SiteHandler:
        return SiteHandler(db_client=db_client)


_entity_router = SiteEntityRouter()
router = _entity_router.router
init_handler = _entity_router.init_handler
get_handler = _entity_router.get_handler
