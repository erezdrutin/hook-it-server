from base64 import b64encode
from functools import partial
from threading import Thread
from time import sleep
from typing import Any

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from loguru import logger as loguru_logger
from pydantic_settings import BaseSettings
from requests import get
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from common.webserver.background_tasks import BackgroundTasks
from common.webserver.middlewares.request_time import ProcessRequestTimeMiddleware
from common.webserver.models import FastAPIAppFlags


class CustomFastAPIApp(FastAPI):
    def __init__(
        self,
        logger: loguru_logger,
        background_tasks: BackgroundTasks,
        settings: BaseSettings,
        static_folder: str | None = None,
        fastapi_flags: FastAPIAppFlags | None = None,
        **kwargs: Any,
    ):
        super().__init__(**kwargs)
        self.logger = logger
        self.settings = settings
        self.background_tasks = background_tasks

        if static_folder:
            self.mount("/static", StaticFiles(directory=static_folder), name="static")

        self._resolve_flags(flags=fastapi_flags or FastAPIAppFlags())

    def _resolve_flags(self, flags: FastAPIAppFlags):
        self._handle_rate_limiting(enabled=flags.rate_limit)
        self._handle_request_time(enabled=flags.request_time)

    def _handle_request_time(self, enabled: bool = False):
        if not enabled:
            return
        self.add_middleware(ProcessRequestTimeMiddleware)

    def _handle_rate_limiting(self, enabled: bool = False):
        if not enabled:
            return
        self.state.limiter = Limiter(key_func=get_remote_address)
        self.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    def configure_routes(self, register_views_func: callable):
        register_views_func(self)

    def add_static_files(self) -> None:
        """
        Adds a static files directory to the app.
        """
        static_folder = self.settings.static_folder
        self.mount("/static", StaticFiles(directory=static_folder), name="static")

    def start_monitor(self) -> None:
        """
        Starts a background timer which will perform a request every 5
        minutes if we have any background tasks running.
        """
        monitor_function = partial(self.task_monitor)
        Thread(target=monitor_function, daemon=True).start()

    def task_monitor(self) -> None:
        """
        Performs a dummy request using the TestClient.
        """
        headers = {
            "Authorization": "Basic "
            + b64encode(f"{self.settings.admin_user}:{self.settings.admin_password}".encode()).decode()
        }
        while True:
            sleep(60 * 5)  # Check every 5 minutes
            active_tasks = self.background_tasks.active_task_count()
            if active_tasks:
                self.logger.info(f"Current active tasks count: {active_tasks}")
                # Send a dummy request to keep the app alive while deployed
                # in Cloud Run (Apparently if the app doesn't receive
                # requests for 10 minutes straight - it goes offline):
                get(f"http://{self.settings.app_host}:{self.settings.app_port}/active-tasks", headers=headers)
