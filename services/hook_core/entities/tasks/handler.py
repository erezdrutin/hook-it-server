from __future__ import annotations

import uuid
from datetime import datetime
from itertools import groupby
from typing import TYPE_CHECKING

from croniter import croniter
from sqlalchemy import select

from common.core_entity.enums import TaskRecurrence, TaskStatus, TaskType
from common.core_entity.handler import AbstractEntityHandler
from services.hook_core.entities.tasks.changelog_engine import TaskChangelogEngine
from services.hook_core.entities.tasks.models import Task, TaskHistory, TaskResponse

if TYPE_CHECKING:
    from common.async_sqlalchemy_client.client import DatabaseClient
    from common.core_entity.changelog import ChangelogEngine


class TaskHandler(AbstractEntityHandler):
    entity_model = Task
    history_model = TaskHistory
    response_model = TaskResponse

    def __init__(self, db_client: DatabaseClient) -> None:
        super().__init__(db_client)

    def _create_changelog_engine(self) -> ChangelogEngine:
        return TaskChangelogEngine()

    async def execute_due_tasks(self) -> list[dict]:
        """Fetch all due tasks, group by (org, type), dispatch to entity handlers per org."""
        from services.hook_core.entities.tasks.registry import TASK_HANDLER_REGISTRY

        all_pending = await self._list_all_pending()

        now = datetime.utcnow()
        due_tasks = [t for t in all_pending if croniter(t.schedule, t.modified_at).get_next(datetime) <= now]

        due_tasks.sort(key=lambda t: (t.organization_id, t.task_type))
        grouped = groupby(due_tasks, key=lambda t: (t.organization_id, t.task_type))

        all_results = []
        for (org_id, task_type), tasks in grouped:
            task_list = list(tasks)
            handler_getter = TASK_HANDLER_REGISTRY.get(TaskType(task_type))
            if not handler_getter:
                all_results.extend(
                    {"task_id": str(t.id), "status": "ERROR", "error": f"No handler for {task_type}"} for t in task_list
                )
                continue

            entity_handler = handler_getter()
            results = await entity_handler.execute_tasks(task_list, str(org_id))
            all_results.extend(results)

        for result in all_results:
            task = next((t for t in due_tasks if str(t.id) == result["task_id"]), None)
            if not task:
                continue

            if result["status"] == "SUCCESS":
                new_status = TaskStatus.SUCCESS if task.recurrence == TaskRecurrence.ONE_TIME else TaskStatus.PENDING
            else:
                new_status = TaskStatus.ERROR

            await self.db_client.update(
                self.entity_model,
                uuid.UUID(result["task_id"]),
                {"status": new_status},
                str(task.organization_id),
                "system",
            )

        return all_results

    async def _list_all_pending(self) -> list:
        """Fetch all PENDING tasks across all organizations."""
        async with self.db_client.session() as session:
            result = await session.execute(
                select(self.entity_model).where(self.entity_model.status == TaskStatus.PENDING)
            )
            return result.scalars().all()
