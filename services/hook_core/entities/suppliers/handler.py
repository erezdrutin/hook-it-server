from __future__ import annotations

from typing import TYPE_CHECKING

from common.core_entity.enums import TaskType
from common.core_entity.handler import AbstractEntityHandler
from services.hook_core.entities.suppliers.changelog_engine import SupplierChangelogEngine
from services.hook_core.entities.suppliers.models import Supplier, SupplierHistory, SupplierResponse

if TYPE_CHECKING:
    from common.async_sqlalchemy_client.client import DatabaseClient
    from common.core_entity.changelog import ChangelogEngine


class SupplierHandler(AbstractEntityHandler):
    task_type = TaskType.SUPPLIER
    entity_model = Supplier
    history_model = SupplierHistory
    response_model = SupplierResponse

    def __init__(self, db_client: DatabaseClient) -> None:
        super().__init__(db_client)

    def _create_changelog_engine(self) -> ChangelogEngine:
        return SupplierChangelogEngine()
