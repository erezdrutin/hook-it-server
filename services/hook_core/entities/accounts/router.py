from __future__ import annotations

from common.async_sqlalchemy_client.client import DatabaseClient
from common.core_entity.router import AbstractEntityRouter
from services.hook_core.entities.accounts.handler import AccountHandler
from services.hook_core.entities.accounts.models import AccountCreate, AccountResponse, AccountUpdate


class AccountEntityRouter(AbstractEntityRouter):
    create_model = AccountCreate
    update_model = AccountUpdate
    response_model = AccountResponse

    def create_handler(self, db_client: DatabaseClient) -> AccountHandler:
        return AccountHandler(db_client=db_client)


_entity_router = AccountEntityRouter()
router = _entity_router.router
init_handler = _entity_router.init_handler
get_handler = _entity_router.get_handler
