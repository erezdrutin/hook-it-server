"""Business logic for the events feature module.

EventHandler orchestrates all event-related operations by delegating
persistence to the DatabaseClient.  It is intentionally unaware of HTTP
concerns — that responsibility belongs exclusively to the router layer.

Events are immutable audit records: there are no update, delete, or
bulk_delete operations.
"""

from __future__ import annotations

import uuid

from common.async_sqlalchemy_client.client import DatabaseClient
from services.hook_core.entities.events.models import BulkCreateEventsRequest, Event, EventCreate, EventResponse


class EventHandler:
    def __init__(self, db_client: DatabaseClient) -> None:
        self.db_client = db_client

    async def list_events(self, organization_id: str, limit: int = 100, offset: int = 0) -> list[EventResponse]:
        """Return a paginated list of events scoped to the given workspace."""
        records = await self.db_client.list(Event, organization_id, limit=limit, offset=offset)
        return [EventResponse.model_validate(record) for record in records]

    async def get_event(self, event_id: uuid.UUID, organization_id: str) -> EventResponse:
        """Return a single event by its primary key.

        Raises:
            RecordNotFoundException: If no event with ``event_id`` exists in
                the workspace.
        """
        record = await self.db_client.get(Event, event_id, organization_id)
        return EventResponse.model_validate(record)

    async def create_event(self, data: EventCreate, organization_id: str, created_by: str) -> EventResponse:
        """Create and persist a new event, returning its full representation."""
        record = await self.db_client.create(Event, data.model_dump(exclude_none=False), organization_id, created_by)
        return EventResponse.model_validate(record)

    async def bulk_create_events(
        self, request: BulkCreateEventsRequest, organization_id: str, created_by: str
    ) -> list[EventResponse]:
        """Batch-insert multiple events in a single transaction."""
        items = [item.model_dump(exclude_none=False) for item in request.items]
        records = await self.db_client.bulk_create(Event, items, organization_id, created_by)
        return [EventResponse.model_validate(record) for record in records]
