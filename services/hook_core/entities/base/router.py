import asyncio
from time import sleep

from fastapi import APIRouter, HTTPException, Request
from fastapi_utils.cbv import cbv
from slowapi import Limiter
from slowapi.util import get_remote_address

from services.hook_core.entities.base.dummy import ResourceNotFoundException

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@cbv(router)
class BaseView:
    # @router.get("/whoami")
    # def who_am_i(self, request: Request, credentials=Depends(is_authorized)):
    #     """
    #     Returns the host on which the app is running.
    #     """
    #     request.app.logger.info("Here Is Your Info Log")
    #     return gethostname()
    #
    @router.get("/example")
    @limiter.limit("3/minute")
    async def example_rate_limit(self, request: Request):
        return {"message": "This endpoint has a custom rate limit of 3 per minute."}

    @router.get("/async-test")
    async def async_test(self, request: Request):
        """Test async route handling"""
        await asyncio.sleep(10)  # Simulate async operation
        return {"message": "Async route working"}

    @router.post("/")
    async def catch_request_hook(self, request: Request):
        req = {"headers": request.headers, "body": await request.body(), "query_params": request.query_params}
        request.app.logger.info(f"Caught Request - {req}")
        return "ok"

    @router.get("/active-tasks")
    def active_tasks(self, request: Request) -> dict:
        """
        Returns the number of active background tasks.
        """
        task_count = request.app.background_tasks.active_task_count()
        return {"active_tasks": task_count}

    @router.get("/trigger-dummy-task")
    def trigger_dummy(self, request: Request):
        """
        Triggers a dummy background task that runs for 30 seconds.
        """

        def long_running_task():
            request.app.logger.info("Starting the dummy background task.")
            sleep(15)
            request.app.logger.info("Finished the dummy background task.")

        request.app.background_tasks.add_task(long_running_task)
        request.app.logger.info("Triggered the dummy background task.")
        return {"status": "Dummy task triggered"}

    @router.get("/exc")
    def trigger_exc(self, request: Request):
        raise Exception("This is a test exception.")

    @router.get("/http_exc")
    def trigger_http_exc(self, request: Request):
        raise HTTPException(status_code=418, detail="This is a test exception.")

    @router.get("/custom_exc")
    def trigger_custom_exc(self, request: Request):
        raise ResourceNotFoundException(resource_id="user_123")
