from fastapi import Depends, FastAPI

from common.async_sqlalchemy_client import DatabaseClient
from common.webserver.security import bearer_scheme
from services.hook_core.base import router as base_router
from services.hook_core.entities import init_all_handlers
from services.hook_core.entities import router as entities_router
from services.hook_core.integrations import router as integrations_router
from services.hook_core.middleware import TenantHeaderMiddleware, swagger_tenant_headers
from services.hook_core.settings import get_settings


def register_views(app: FastAPI) -> FastAPI:
    settings = get_settings()
    db_client = DatabaseClient(
        database_url=settings.session_pooled_db_url,
        pool_size=settings.database_pool_size,
        max_overflow=settings.database_pool_max_overflow,
        echo=settings.database_echo,
    )
    init_all_handlers(db_client)

    app.add_middleware(TenantHeaderMiddleware)

    app.include_router(router=base_router, tags=["Base Routes"])

    # Shared dependency so Swagger renders header input fields.
    _deps = [Depends(swagger_tenant_headers), Depends(bearer_scheme)]

    app.include_router(router=integrations_router, prefix="/integrations", dependencies=_deps)
    app.include_router(router=entities_router, prefix="/entities", dependencies=_deps)

    return app
