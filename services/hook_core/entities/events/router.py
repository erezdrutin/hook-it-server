"""HTTP layer for the events feature module.

Wires together the FastAPI router, CBV class, and handler initialisation.
All request parsing and response shaping lives here; business logic is
delegated entirely to EventHandler.

Events are immutable audit records: there are no PATCH, DELETE, or bulk
delete routes.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Request
from fastapi_utils.cbv import cbv

from common.async_sqlalchemy_client.client import DatabaseClient
from services.hook_core.entities.events.handler import EventHandler
from services.hook_core.entities.events.models import BulkCreateEventsRequest, EventCreate, EventResponse

router = APIRouter()

_handler: EventHandler | None = None


def init_handler(db_client: DatabaseClient) -> None:
    """Initialise the module-level handler singleton.

    Must be called once at application startup before any requests are served.

    Args:
        db_client: A configured :class:`DatabaseClient` instance.
    """
    global _handler
    _handler = EventHandler(db_client=db_client)


def get_handler() -> EventHandler:
    """Return the module-level handler singleton.

    Raises:
        RuntimeError: If :func:`init_handler` has not been called first.
    """
    if _handler is None:
        raise RuntimeError("EventHandler is not initialised. Call init_handler() at startup.")
    return _handler


@cbv(router)
class EventView:
    @router.post("/bulk", response_model=list[EventResponse], summary="Bulk create events", status_code=201)
    async def bulk_create_events(self, request: Request, body: BulkCreateEventsRequest) -> list[EventResponse]:
        organization_id = request.state.auth.organization_id
        created_by = request.state.auth.user_id
        return await get_handler().bulk_create_events(
            request=body, organization_id=organization_id, created_by=created_by
        )

    @router.get("/", response_model=list[EventResponse], summary="List events")
    async def list_events(self, request: Request, limit: int = 100, offset: int = 0) -> list[EventResponse]:
        organization_id = request.state.auth.organization_id
        return await get_handler().list_events(organization_id=organization_id, limit=limit, offset=offset)

    @router.get("/{event_id}", response_model=EventResponse, summary="Get an event")
    async def get_event(self, request: Request, event_id: uuid.UUID) -> EventResponse:
        organization_id = request.state.auth.organization_id
        return await get_handler().get_event(event_id=event_id, organization_id=organization_id)

    @router.post("/", response_model=EventResponse, summary="Create an event", status_code=201)
    async def create_event(self, request: Request, body: EventCreate) -> EventResponse:
        organization_id = request.state.auth.organization_id
        created_by = request.state.auth.user_id
        return await get_handler().create_event(data=body, organization_id=organization_id, created_by=created_by)
