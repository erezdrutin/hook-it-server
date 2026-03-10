"""Unit tests for services/hook_core/entities/events/handler.py.

All database interactions are mocked at the DatabaseClient boundary so that
handler business logic can be verified without a live database connection.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from common.core_entity.test_handler import NOW, ORGANIZATION_ID, USER_ID
from services.hook_core.entities.events.handler import EventHandler
from services.hook_core.entities.events.models import EntityType, EventCreate, EventResponse, EventStatus


class TestEventHandler:
    def make_record_factory(self) -> Callable[..., SimpleNamespace]:
        def factory(
            entity_id: uuid.UUID | None = None,
            name: str = "User Provisioned",
            entity_type: EntityType = EntityType.User,
            status: EventStatus = EventStatus.Success,
        ) -> SimpleNamespace:
            return SimpleNamespace(
                id=entity_id or uuid.uuid4(),
                name=name,
                description=None,
                entity_type=entity_type,
                entity_ids=None,
                status=status,
                organization_id=ORGANIZATION_ID,
                created_by=USER_ID,
                created_at=NOW,
            )

        return factory

    def _get_create_payload(self) -> dict[str, Any]:
        return {"name": "Asset Created", "entity_type": EntityType.Asset, "status": EventStatus.Success}

    def _make_handler(self) -> tuple[EventHandler, MagicMock]:
        mock_db_client = MagicMock()
        handler = EventHandler(db_client=mock_db_client)
        return handler, mock_db_client

    @pytest.mark.asyncio
    async def test_list_events_returns_responses(self) -> None:
        handler, mock_db = self._make_handler()
        factory = self.make_record_factory()
        records = [factory(), factory()]
        mock_db.list = AsyncMock(return_value=records)

        results = await handler.list_events(ORGANIZATION_ID)

        assert len(results) == 2
        assert all(isinstance(r, EventResponse) for r in results)

    @pytest.mark.asyncio
    async def test_get_event_returns_response(self) -> None:
        handler, mock_db = self._make_handler()
        factory = self.make_record_factory()
        event_id = uuid.uuid4()
        record = factory(entity_id=event_id)
        mock_db.get = AsyncMock(return_value=record)

        result = await handler.get_event(event_id, ORGANIZATION_ID)

        assert isinstance(result, EventResponse)
        assert result.id == event_id

    @pytest.mark.asyncio
    async def test_create_event_returns_response(self) -> None:
        handler, mock_db = self._make_handler()
        factory = self.make_record_factory()
        payload = EventCreate(**self._get_create_payload())
        record = factory()
        mock_db.create = AsyncMock(return_value=record)

        result = await handler.create_event(payload, ORGANIZATION_ID, USER_ID)

        assert isinstance(result, EventResponse)
