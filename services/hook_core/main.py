import asyncio
from pathlib import Path

from common.webserver import WebServer
from services.hook_core.router import register_views
from services.hook_core.settings import get_settings


async def main():
    settings = get_settings()
    server = WebServer(
        settings=settings,
        logger_config_path=Path(settings.logger_config),
        register_views_func=register_views,
        port=settings.hook_core_port,
    )
    await server.run()


if __name__ == "__main__":
    asyncio.run(main())
