"""Handler for managing deferred task creation and scheduling."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any

from common.core_entity.enums import TaskOperation, TaskRecurrence, TaskType

if TYPE_CHECKING:
    from pydantic import BaseModel

    from common.async_sqlalchemy_client.client import DatabaseClient


class DeferredTaskHandler:
    """Manages deferred task creation and future timestamp detection."""

    def __init__(
        self, db_client: DatabaseClient, entity_model: type, task_type: TaskType | None, pending_status: str = "Pending"
    ) -> None:
        self.db_client = db_client
        self.entity_model = entity_model
        self.task_type = task_type
        self.pending_status = pending_status

    @staticmethod
    def is_future(dt: datetime) -> bool:
        """Return True if *dt* is in the future."""
        if dt.tzinfo is None:
            return dt > datetime.now(tz=timezone.utc).replace(tzinfo=None)
        return dt > datetime.now(tz=timezone.utc)

    def _build_task(
        self,
        operation: TaskOperation,
        payload: dict[str, Any],
        scheduled_at: datetime,
        entity_id: Any = None,
    ) -> BaseModel:
        """Build a TaskCreate model for deferred execution (does not persist)."""
        from services.hook_core.entities.tasks.models import TaskCreate

        return TaskCreate(
            task_type=self.task_type,
            operation=operation,
            recurrence=TaskRecurrence.ONE_TIME,
            payload={**payload, "entity_id": str(entity_id)} if entity_id else payload,
            schedule=f"{scheduled_at.minute} {scheduled_at.hour} {scheduled_at.day} {scheduled_at.month} *",
        )

    async def _create_tasks(self, tasks: list[BaseModel], organization_id: str, modified_by: str) -> list[BaseModel]:
        """Persist a list of TaskCreate models via the task handler."""
        if not tasks:
            return []
        from services.hook_core.entities.tasks.router import get_handler as get_task_handler

        return await get_task_handler().create(tasks, organization_id, modified_by)

    async def process_bulk_create(
        self, items: list[BaseModel], active_status: str
    ) -> tuple[list[dict[str, Any]], list[tuple[datetime, int]]]:
        """Separate immediate and deferred items. Returns (immediate_items, deferred_metadata)."""
        immediate_items = []
        deferred_metadata = []

        for item in items:
            payload = item.model_dump(exclude_none=True)
            modified_at = payload.pop("modified_at", None)

            if modified_at and self.is_future(modified_at):
                payload["status"] = self.pending_status
                immediate_items.append(payload)
                deferred_metadata.append((modified_at, len(immediate_items) - 1))
            else:
                immediate_items.append(payload)

        return immediate_items, deferred_metadata

    async def schedule_bulk_create_tasks(
        self,
        records: list[Any],
        deferred_metadata: list[tuple[datetime, int]],
        active_status: str,
        organization_id: str,
        created_by: str,
    ) -> list[BaseModel]:
        """Schedule activation tasks for deferred bulk creates."""
        tasks = [
            self._build_task(
                operation=TaskOperation.UPDATE,
                payload={"status": active_status},
                scheduled_at=modified_at,
                entity_id=records[idx].id,
            )
            for modified_at, idx in deferred_metadata
        ]
        return await self._create_tasks(tasks, organization_id, created_by)

    async def process_bulk_update(
        self, items: list[BaseModel | dict[str, Any]], organization_id: str, modified_by: str
    ) -> tuple[list[dict[str, Any]], list[BaseModel]]:
        """Separate immediate and deferred updates. Returns (immediate_items, deferred_tasks)."""
        immediate_items = []
        deferred_task_models = []

        for item in items:
            data = item.model_dump(exclude_unset=True) if hasattr(item, "model_dump") else item
            modified_at = data.pop("modified_at", None)

            if modified_at and self.is_future(modified_at):
                deferred_task_models.append(
                    self._build_task(
                        operation=TaskOperation.UPDATE,
                        payload=data,
                        scheduled_at=modified_at,
                        entity_id=data.get("id"),
                    )
                )
            else:
                immediate_items.append(data)

        deferred_tasks = await self._create_tasks(deferred_task_models, organization_id, modified_by)
        return immediate_items, deferred_tasks

    async def process_bulk_delete(
        self, record_ids: list[uuid.UUID], modified_at: datetime | None, organization_id: str, modified_by: str
    ) -> list[BaseModel] | None:
        """If modified_at is future, create deferred delete tasks. Returns tasks or None."""
        if not modified_at or not self.is_future(modified_at):
            return None

        tasks = [
            self._build_task(
                operation=TaskOperation.DELETE,
                payload={},
                scheduled_at=modified_at,
                entity_id=entity_id,
            )
            for entity_id in record_ids
        ]
        return await self._create_tasks(tasks, organization_id, modified_by)
