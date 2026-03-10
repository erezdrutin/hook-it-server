from __future__ import annotations

from typing import TYPE_CHECKING

from common.core_entity.enums import TaskType
from common.core_entity.handler import AbstractEntityHandler
from services.hook_core.entities.storages.changelog_engine import StorageChangelogEngine
from services.hook_core.entities.storages.models import Storage, StorageHistory, StorageResponse

if TYPE_CHECKING:
    from common.async_sqlalchemy_client.client import DatabaseClient
    from common.core_entity.changelog import ChangelogEngine


class StorageHandler(AbstractEntityHandler):
    task_type = TaskType.STORAGE
    entity_model = Storage
    history_model = StorageHistory
    response_model = StorageResponse

    def __init__(self, db_client: DatabaseClient) -> None:
        super().__init__(db_client)

    def _create_changelog_engine(self) -> ChangelogEngine:
        return StorageChangelogEngine()
