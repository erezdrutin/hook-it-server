from __future__ import annotations

from typing import TYPE_CHECKING

from common.core_entity.router import AbstractEntityRouter
from services.hook_core.entities.tasks.handler import TaskHandler
from services.hook_core.entities.tasks.models import TaskCreate, TaskResponse, TaskUpdate

if TYPE_CHECKING:
    from common.async_sqlalchemy_client.client import DatabaseClient


class TaskEntityRouter(AbstractEntityRouter):
    create_model = TaskCreate
    update_model = TaskUpdate
    response_model = TaskResponse

    def create_handler(self, db_client: DatabaseClient) -> TaskHandler:
        return TaskHandler(db_client=db_client)


_entity_router = TaskEntityRouter()
router = _entity_router.router
init_handler = _entity_router.init_handler
get_handler = _entity_router.get_handler


@router.post("/execute")
async def execute_due_tasks():
    """Called by pg_cron every hour. API key validated by middleware."""
    handler = get_handler()
    results = await handler.execute_due_tasks()
    return {"executed": len(results), "results": results}
