from collections.abc import Callable
from pathlib import Path

import uvicorn
from fastapi import Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic_settings import BaseSettings

from common.webserver.background_tasks import BackgroundTasks
from common.webserver.custom_fastapi_app import CustomFastAPIApp
from common.webserver.logger import CustomizeLogger
from common.webserver.middlewares.exceptions import CustomExceptionMiddleware
from common.webserver.middlewares.request_id import RequestIDMiddleware
from common.webserver.security import APIKeyValidator


class WebServer:
    def __init__(
        self,
        logger_config_path: Path,
        settings: BaseSettings,
        register_views_func: Callable,
        host: str = "0.0.0.0",
        port: int = 8000,
    ):
        self.logger = CustomizeLogger.make_logger(logger_config_path)
        self.settings = settings
        self.host = host
        self.port = port
        self.api_key_validator = APIKeyValidator(settings=self.settings)
        self.background_tasks = BackgroundTasks()
        self.app = self._create_app(register_views_func=register_views_func)

    def _create_app(self, register_views_func: Callable) -> CustomFastAPIApp:
        app = CustomFastAPIApp(
            settings=self.settings,
            logger=self.logger,
            background_tasks=self.background_tasks,
            dependencies=[Depends(self.api_key_validator.validate_api_key)],
        )
        app.configure_routes(register_views_func=register_views_func)

        # CORS
        cors_origins = getattr(self.settings, "cors_allowed_origins", [])
        if cors_origins:
            app.add_middleware(
                CORSMiddleware,
                allow_origins=cors_origins,
                allow_credentials=True,
                allow_methods=["*"],
                allow_headers=["*"],
            )

        # Exceptions handlers (mw for Exceptions, and handler for HTTPException):
        app.add_middleware(CustomExceptionMiddleware)
        app.add_exception_handler(HTTPException, CustomExceptionMiddleware.common_exception_handler)

        # RequestIDMiddleware must be added LAST so it is the outermost middleware.
        # This ensures the request_id context var is set before any BaseHTTPMiddleware
        # (which spawns inner tasks with copied contexts) and remains set when
        # uvicorn emits its access log after the app returns.
        app.add_middleware(RequestIDMiddleware)

        self.logger.info("FastAPI app created.")
        return app

    async def run(self):
        # Start the monitoring thread before running the app
        self.app.start_monitor()

        config = uvicorn.Config(self.app, host=self.host, port=self.port, log_config=None)
        server = uvicorn.Server(config)
        await server.serve()
