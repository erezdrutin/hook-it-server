from fastapi import APIRouter, Request
from fastapi_utils.cbv import cbv

router = APIRouter()


@cbv(router)
class BaseView:
    @router.get("/health")
    async def health(self, request: Request) -> dict:
        return {"status": "ok"}

    @router.get("/active-tasks")
    def active_tasks(self, request: Request) -> dict:
        task_count = request.app.background_tasks.active_task_count()
        return {"active_tasks": task_count}
