# NOTE: Do NOT add ``from __future__ import annotations`` to this module.
# FastAPI requires eagerly-evaluated type annotations for request body parsing,
# and the closure-based route registration pattern depends on this behaviour.

import uuid
from abc import ABC, abstractmethod
from datetime import datetime

from fastapi import APIRouter, Query, Request

from common.async_sqlalchemy_client.client import DatabaseClient


class AbstractEntityRouter(ABC):
    """Abstract base router for entity CRUD, bulk, history, and changelog endpoints.

    Subclasses must define class attributes::

        create_model            — Pydantic model for creation requests
        update_model            — Pydantic model for update requests
        response_model          — Pydantic response model for entity data
        history_response_model  — Pydantic response model for history data

    Optional class attributes::

        (none currently)

    Subclasses must implement::

        create_handler(db_client) -> AbstractEntityHandler

    Usage::

        class AssetEntityRouter(AbstractEntityRouter):
            create_model = AssetCreate
            update_model = AssetUpdate
            response_model = AssetResponse
            history_response_model = AssetHistoryResponse

            def create_handler(self, db_client):
                return AssetHandler(db_client=db_client)

        _entity_router = AssetEntityRouter()
        router = _entity_router.router
        init_handler = _entity_router.init_handler
        get_handler = _entity_router.get_handler
    """

    create_model: type
    update_model: type
    response_model: type

    def __init__(self) -> None:
        self._handler = None
        self.router = APIRouter()
        self._register_routes()

    @abstractmethod
    def create_handler(self, db_client: DatabaseClient):
        """Instantiate and return the concrete entity handler."""
        ...

    def init_handler(self, db_client: DatabaseClient) -> None:
        """Create and store the handler instance.  Called once at service startup."""
        self._handler = self.create_handler(db_client)

    def get_handler(self):
        """Return the initialised handler, raising if *init_handler* was not called."""
        if self._handler is None:
            raise RuntimeError(f"{type(self).__name__} handler not initialised. Call init_handler() first.")
        return self._handler

    # ------------------------------------------------------------------
    # Route registration — override individual methods to customise
    # ------------------------------------------------------------------

    def _register_routes(self) -> None:
        """Register all standard routes on ``self.router``."""
        self._register_get_route()
        self._register_create_route()
        self._register_update_route()
        self._register_delete_route()
        self._register_history_routes()

    def _register_get_route(self) -> None:
        get_handler = self.get_handler

        @self.router.get("/")
        async def get_entities(
            request: Request,
            ids: list[uuid.UUID] | None = Query(default=None),
            limit: int = Query(100, ge=1, le=1000),
            offset: int = Query(0, ge=0),
        ):
            organization_id = request.state.auth.organization_id
            return await get_handler().get(organization_id, ids=ids, limit=limit, offset=offset)

    def _register_create_route(self) -> None:
        get_handler = self.get_handler
        CreateModel = self.create_model

        @self.router.post("/", status_code=201)
        async def create_entities(request: Request, body: list[CreateModel]):
            organization_id = request.state.auth.organization_id
            created_by = request.state.auth.user_id
            return await get_handler().create(body, organization_id, created_by)

    def _register_update_route(self) -> None:
        get_handler = self.get_handler
        UpdateModel = self.update_model

        @self.router.patch("/")
        async def update_entities(request: Request, body: list[UpdateModel]):
            organization_id = request.state.auth.organization_id
            modified_by = request.state.auth.user_id
            return await get_handler().update(body, organization_id, modified_by)

    def _register_delete_route(self) -> None:
        get_handler = self.get_handler

        @self.router.delete("/")
        async def delete_entities(
            request: Request,
            body: list[uuid.UUID],
            modified_at: datetime | None = Query(default=None),
        ):
            organization_id = request.state.auth.organization_id
            modified_by = request.state.auth.user_id
            return await get_handler().delete(body, organization_id, modified_by, modified_at=modified_at)

    # -- History / Changelog ------------------------------------------

    def _register_history_routes(self) -> None:
        get_handler = self.get_handler

        @self.router.get("/history")
        async def get_history(
            request: Request,
            entity_ids: list[uuid.UUID] | None = Query(default=None),
            limit: int = Query(100, ge=1, le=1000),
            offset: int = Query(0, ge=0),
        ):
            organization_id = request.state.auth.organization_id
            return await get_handler().get_history(
                organization_id, entity_ids=entity_ids, limit=limit, offset=offset
            )

        @self.router.get("/history/changelog")
        async def get_changelog(
            request: Request,
            entity_ids: list[uuid.UUID] = Query(...),
            limit: int = Query(100, ge=1, le=1000),
            offset: int = Query(0, ge=0),
        ):
            organization_id = request.state.auth.organization_id
            return await get_handler().get_changelog(entity_ids, organization_id, limit=limit, offset=offset)

        @self.router.get("/history/diff")
        async def get_diff(
            request: Request,
            entity_ids: list[uuid.UUID] = Query(...),
            limit: int = Query(100, ge=1, le=1000),
            offset: int = Query(0, ge=0),
        ):
            organization_id = request.state.auth.organization_id
            return await get_handler().get_diff(entity_ids, organization_id, limit=limit, offset=offset)
