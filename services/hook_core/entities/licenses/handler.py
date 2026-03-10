from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from common.core_entity.enums import TaskType
from common.core_entity.handler import AbstractEntityHandler
from services.hook_core.entities.licenses.changelog_engine import LicenseChangelogEngine
from services.hook_core.entities.licenses.models import License, LicenseHistory, LicenseResponse

if TYPE_CHECKING:
    import uuid

    from common.async_sqlalchemy_client.client import DatabaseClient
    from common.core_entity.changelog import ChangelogEngine


class LicenseHandler(AbstractEntityHandler):
    task_type = TaskType.LICENSE
    entity_model = License
    history_model = LicenseHistory
    response_model = LicenseResponse

    def __init__(self, db_client: DatabaseClient) -> None:
        super().__init__(db_client)

    def _create_changelog_engine(self) -> ChangelogEngine:
        return LicenseChangelogEngine()

    async def delete(
        self,
        record_ids: list[uuid.UUID],
        organization_id: str,
        modified_by: str,
        *,
        modified_at: datetime | None = None,
    ) -> list:
        """Soft-delete multiple licenses by setting their status to 'archived'.

        Uses bulk_update with {"status": "archived"} to bypass the uppercase
        "Archived" value that DatabaseClient.bulk_delete() would set.
        """
        tasks = await self._deferred_handler.process_bulk_delete(
            record_ids, modified_at, organization_id, modified_by
        )
        if tasks:
            return tasks

        items = [{"id": lid, "status": "archived"} for lid in record_ids]
        records = await self.db_client.bulk_update(self.entity_model, items, organization_id, modified_by)
        return [self.response_model.model_validate(r) for r in records]
