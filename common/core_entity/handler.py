from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from datetime import datetime
from typing import TYPE_CHECKING, Any

from common.core_entity.changelog import ChangelogEngine, FieldDiffResponse, VersionDiffResponse, VersionSummaryResponse
from common.core_entity.deferred_handler import DeferredTaskHandler
from common.core_entity.enums import TaskOperation, TaskType

if TYPE_CHECKING:
    from pydantic import BaseModel

    from common.async_sqlalchemy_client.client import DatabaseClient


class AbstractEntityHandler(ABC):
    """Abstract handler providing standard CRUD, bulk, history, and changelog operations.

    Subclasses must define class attributes:
        entity_model: SQLAlchemy model for the entity table.
        history_model: SQLAlchemy model for the entity's history table.
        response_model: Pydantic response model (must set ``from_attributes = True``).
        task_type: TaskType for deferred operations (optional).

    Subclasses must implement:
        _create_changelog_engine() -> ChangelogEngine
    """

    entity_model: type
    history_model: type
    response_model: type
    task_type: TaskType | None = None
    _pending_status: str = "Pending"
    _active_status: str = "Active"

    def __init__(self, db_client: DatabaseClient) -> None:
        self.db_client = db_client
        self._changelog_engine = self._create_changelog_engine()
        self._deferred_handler = DeferredTaskHandler(
            db_client=db_client,
            entity_model=self.entity_model,
            task_type=self.task_type,
            pending_status=self._pending_status,
        )

    @abstractmethod
    def _create_changelog_engine(self) -> ChangelogEngine:
        """Return a configured ChangelogEngine for this entity."""
        ...

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    async def get(
        self, organization_id: str, *, ids: list[uuid.UUID] | None = None, limit: int = 100, offset: int = 0
    ) -> list[BaseModel]:
        """Return entities — all (paginated) or filtered by IDs."""
        if ids:
            records = await self.db_client.get_many(self.entity_model, ids, organization_id)
        else:
            records = await self.db_client.list(self.entity_model, organization_id, limit=limit, offset=offset)
        return [self.response_model.model_validate(r) for r in records]

    async def create(self, items: list[BaseModel], organization_id: str, created_by: str) -> list[BaseModel]:
        """Batch-insert multiple entity records in a single transaction."""
        immediate_items, deferred_metadata = await self._deferred_handler.process_bulk_create(
            items, self._active_status
        )
        records = await self.db_client.bulk_create(self.entity_model, immediate_items, organization_id, created_by)
        await self._deferred_handler.schedule_bulk_create_tasks(
            records, deferred_metadata, self._active_status, organization_id, created_by
        )
        return [self.response_model.model_validate(r) for r in records]

    async def update(
        self, items: list[BaseModel | dict[str, Any]], organization_id: str, modified_by: str
    ) -> list[BaseModel]:
        """Batch-update multiple entity records.

        All immediate updates are executed atomically. If any update fails,
        the entire transaction is rolled back and an exception is raised.
        Deferred updates are scheduled as separate tasks.
        """
        immediate_items, deferred_tasks = await self._deferred_handler.process_bulk_update(
            items, organization_id, modified_by
        )

        if not immediate_items:
            return deferred_tasks

        records = await self.db_client.bulk_update(self.entity_model, immediate_items, organization_id, modified_by)
        return [self.response_model.model_validate(r) for r in records] + deferred_tasks

    async def delete(
        self,
        record_ids: list[uuid.UUID],
        organization_id: str,
        modified_by: str,
        *,
        modified_at: datetime | None = None,
    ) -> list[BaseModel]:
        """Batch soft-delete multiple entities."""
        tasks = await self._deferred_handler.process_bulk_delete(record_ids, modified_at, organization_id, modified_by)
        if tasks:
            return tasks

        records = await self.db_client.bulk_delete(self.entity_model, record_ids, organization_id, modified_by)
        return [self.response_model.model_validate(r) for r in records]

    # ------------------------------------------------------------------
    # History
    # ------------------------------------------------------------------

    async def get_history(
        self, organization_id: str, *, entity_ids: list[uuid.UUID] | None = None, limit: int = 100, offset: int = 0
    ) -> list[Any]:
        """Return history records — all (paginated) or filtered by entity IDs."""
        return await self.db_client.list_history(
            self.history_model, organization_id, limit=limit, offset=offset, entity_ids=entity_ids
        )

    # ------------------------------------------------------------------
    # Changelog
    # ------------------------------------------------------------------

    async def get_changelog(
        self, entity_ids: list[uuid.UUID], organization_id: str, *, limit: int = 100, offset: int = 0
    ) -> list[VersionSummaryResponse]:
        """Return human-readable changelogs for given entities."""
        records = await self.db_client.get_entities_history(
            self.history_model, entity_ids, organization_id, limit=limit, offset=offset, ascending=True
        )
        summaries = self._changelog_engine.run(records)
        return [
            VersionSummaryResponse(
                version=s.version,
                changed_at=s.changed_at,
                change_type=s.change_type,
                modified_by=s.modified_by,
                summary=s.summary,
            )
            for s in summaries
        ]

    async def get_diff(
        self, entity_ids: list[uuid.UUID], organization_id: str, *, limit: int = 100, offset: int = 0
    ) -> list[VersionDiffResponse]:
        """Return field-level diffs for given entities."""
        records = await self.db_client.get_entities_history(
            self.history_model, entity_ids, organization_id, limit=limit, offset=offset, ascending=True
        )
        diffs = self._changelog_engine.run_diff(records)
        return [
            VersionDiffResponse(
                version=d.version,
                changed_at=d.changed_at,
                change_type=d.change_type,
                modified_by=d.modified_by,
                diffs=[
                    FieldDiffResponse(
                        field=fd.field,
                        old_value=fd.old_value,
                        new_value=fd.new_value,
                        label=fd.meta.label,
                        field_type=fd.meta.field_type.value,
                    )
                    for fd in d.diffs
                ],
            )
            for d in diffs
        ]

    async def execute_tasks(self, tasks: list[Any], organization_id: str) -> list[dict[str, str]]:
        """Execute a batch of due tasks. Called by the /tasks/execute endpoint."""
        results = []
        for task in tasks:
            try:
                payload = dict(task.payload)
                entity_id = payload.pop("entity_id", None)

                if task.operation == TaskOperation.CREATE:
                    await self.create([self.create_model(**payload)], organization_id, "system")
                elif task.operation == TaskOperation.UPDATE:
                    await self.update([self.update_model(**payload)], organization_id, "system")
                elif task.operation == TaskOperation.DELETE:
                    await self.delete([uuid.UUID(entity_id)], organization_id, "system")

                results.append({"task_id": str(task.id), "status": "SUCCESS"})
            except Exception as exc:
                results.append({"task_id": str(task.id), "status": "ERROR", "error": str(exc)})
        return results
