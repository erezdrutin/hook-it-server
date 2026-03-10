"""Unit tests for services/hook_core/entities/tasks/handler.py.

All database interactions are mocked at the DatabaseClient boundary so that
handler business logic can be verified without a live database connection.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

from common.core_entity.enums import TaskOperation, TaskRecurrence, TaskStatus, TaskType
from common.core_entity.test_handler import NOW, ORGANIZATION_ID, USER_ID, BaseEntityHandlerTest
from services.hook_core.entities.tasks.handler import TaskHandler
from services.hook_core.entities.tasks.models import Task, TaskCreate, TaskHistory, TaskResponse, TaskUpdate


class TestTaskHandler(BaseEntityHandlerTest):
    handler_class = TaskHandler
    entity_model = Task
    history_model = TaskHistory
    response_model = TaskResponse
    create_model = TaskCreate
    update_model = TaskUpdate

    def make_record_factory(self) -> Callable[..., SimpleNamespace]:
        def factory(
            entity_id: uuid.UUID | None = None,
            task_type: TaskType = TaskType.ASSET,
            operation: TaskOperation = TaskOperation.CREATE,
            recurrence: TaskRecurrence = TaskRecurrence.ONE_TIME,
            status: TaskStatus = TaskStatus.PENDING,
            archived: bool = False,
        ) -> SimpleNamespace:
            return SimpleNamespace(
                id=entity_id or uuid.uuid4(),
                task_type=task_type,
                operation=operation,
                recurrence=recurrence,
                payload={"entity_id": str(uuid.uuid4()), "status": "Active"},
                schedule="0 12 * * *",
                status=TaskStatus.ARCHIVED if archived else status,
                organization_id=ORGANIZATION_ID,
                created_by=USER_ID,
                created_at=NOW,
                modified_by=USER_ID,
                modified_at=NOW,
            )

        return factory

    def _get_create_payload(self) -> dict[str, Any]:
        return {
            "task_type": TaskType.ASSET,
            "operation": TaskOperation.CREATE,
            "recurrence": TaskRecurrence.ONE_TIME,
            "payload": {"status": "Active"},
            "schedule": "0 12 * * *",
        }

    def _get_update_payload(self) -> dict[str, Any]:
        return {"status": TaskStatus.SUCCESS}

    def _get_partial_update_payload(self) -> dict[str, Any]:
        return {"payload": {"status": "Disabled"}}
