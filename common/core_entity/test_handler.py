"""Base test class for entity handlers.

Subclasses must define:
    - handler_class: The handler class to test
    - entity_model: SQLAlchemy entity model
    - history_model: SQLAlchemy history model
    - response_model: Pydantic response model
    - create_model: Pydantic create model
    - update_model: Pydantic update model
    - make_record_factory: Callable that returns a factory function
"""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from collections.abc import Callable
from datetime import datetime
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from common.async_sqlalchemy_client.exceptions import RecordNotFoundException

if TYPE_CHECKING:
    from common.core_entity.handler import AbstractEntityHandler

ORGANIZATION_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")
USER_ID = "user-abc"
NOW = datetime(2024, 1, 15, 12, 0, 0)


class BaseEntityHandlerTest(ABC):
    """Base test class for entity handlers."""

    handler_class: type[AbstractEntityHandler]
    entity_model: type
    history_model: type
    response_model: type
    create_model: type
    update_model: type

    @abstractmethod
    def make_record_factory(self) -> Callable[..., SimpleNamespace]:
        """Return a factory function that creates test records."""
        ...

    def _make_handler(self) -> tuple[Any, MagicMock]:
        """Return a (handler, mock_db_client) pair."""
        mock_db_client = MagicMock()
        handler = self.handler_class(db_client=mock_db_client)
        return handler, mock_db_client

    # ---------------------------------------------------------------------------
    # get (with IDs)
    # ---------------------------------------------------------------------------

    @pytest.mark.asyncio
    async def test_get_returns_response(self) -> None:
        handler, mock_db = self._make_handler()
        factory = self.make_record_factory()
        entity_id = uuid.uuid4()
        record = factory(entity_id=entity_id)
        mock_db.get_many = AsyncMock(return_value=[record])

        result = await handler.get(ORGANIZATION_ID, ids=[entity_id])

        assert len(result) == 1
        assert isinstance(result[0], self.response_model)
        assert result[0].id == entity_id

    @pytest.mark.asyncio
    async def test_get_calls_db_with_correct_args(self) -> None:
        handler, mock_db = self._make_handler()
        factory = self.make_record_factory()
        entity_id = uuid.uuid4()
        record = factory(entity_id=entity_id)
        mock_db.get_many = AsyncMock(return_value=[record])

        await handler.get(ORGANIZATION_ID, ids=[entity_id])

        mock_db.get_many.assert_awaited_once_with(self.entity_model, [entity_id], ORGANIZATION_ID)

    @pytest.mark.asyncio
    async def test_get_propagates_record_not_found(self) -> None:
        handler, mock_db = self._make_handler()
        mock_db.get_many = AsyncMock(side_effect=RecordNotFoundException(message="Not found"))

        with pytest.raises(RecordNotFoundException):
            await handler.get(ORGANIZATION_ID, ids=[uuid.uuid4()])

    # ---------------------------------------------------------------------------
    # get (without IDs - list all)
    # ---------------------------------------------------------------------------

    @pytest.mark.asyncio
    async def test_get_list_returns_list_of_responses(self) -> None:
        handler, mock_db = self._make_handler()
        factory = self.make_record_factory()
        records = [factory(), factory()]
        mock_db.list = AsyncMock(return_value=records)

        results = await handler.get(ORGANIZATION_ID)

        assert len(results) == 2
        assert all(isinstance(r, self.response_model) for r in results)

    @pytest.mark.asyncio
    async def test_get_list_passes_pagination_args(self) -> None:
        handler, mock_db = self._make_handler()
        mock_db.list = AsyncMock(return_value=[])

        await handler.get(ORGANIZATION_ID, limit=25, offset=50)

        mock_db.list.assert_awaited_once_with(self.entity_model, ORGANIZATION_ID, limit=25, offset=50)

    @pytest.mark.asyncio
    async def test_get_list_returns_empty_list_when_no_records(self) -> None:
        handler, mock_db = self._make_handler()
        mock_db.list = AsyncMock(return_value=[])

        results = await handler.get(ORGANIZATION_ID)

        assert results == []

    # ---------------------------------------------------------------------------
    # create
    # ---------------------------------------------------------------------------

    @pytest.mark.asyncio
    async def test_create_returns_response(self) -> None:
        handler, mock_db = self._make_handler()
        factory = self.make_record_factory()
        payload = self.create_model(**self._get_create_payload())
        record = factory()
        mock_db.bulk_create = AsyncMock(return_value=[record])

        results = await handler.create([payload], ORGANIZATION_ID, USER_ID)

        assert len(results) == 1
        assert isinstance(results[0], self.response_model)

    @pytest.mark.asyncio
    async def test_create_calls_db_with_payload_data(self) -> None:
        handler, mock_db = self._make_handler()
        factory = self.make_record_factory()
        payload = self.create_model(**self._get_create_payload())
        record = factory()
        mock_db.bulk_create = AsyncMock(return_value=[record])

        await handler.create([payload], ORGANIZATION_ID, USER_ID)

        call_kwargs = mock_db.bulk_create.call_args
        assert call_kwargs.args[0] is self.entity_model
        assert call_kwargs.args[2] == ORGANIZATION_ID
        assert call_kwargs.args[3] == USER_ID

    @pytest.mark.asyncio
    async def test_create_multiple_entities(self) -> None:
        handler, mock_db = self._make_handler()
        factory = self.make_record_factory()
        payloads = [self.create_model(**self._get_create_payload()) for _ in range(3)]
        records = [factory() for _ in range(3)]
        mock_db.bulk_create = AsyncMock(return_value=records)

        results = await handler.create(payloads, ORGANIZATION_ID, USER_ID)

        assert len(results) == 3
        assert all(isinstance(r, self.response_model) for r in results)
        call_kwargs = mock_db.bulk_create.call_args
        items_arg = call_kwargs.args[1]
        assert len(items_arg) == 3

    # ---------------------------------------------------------------------------
    # update
    # ---------------------------------------------------------------------------

    @pytest.mark.asyncio
    async def test_update_returns_updated_response(self) -> None:
        handler, mock_db = self._make_handler()
        factory = self.make_record_factory()
        entity_id = uuid.uuid4()
        items = [{"id": entity_id, **self._get_update_payload()}]
        updated_record = factory(entity_id=entity_id)
        mock_db.bulk_update = AsyncMock(return_value=[updated_record])

        results = await handler.update(items, ORGANIZATION_ID, USER_ID)

        assert len(results) == 1
        assert isinstance(results[0], self.response_model)
        assert results[0].id == entity_id

    @pytest.mark.asyncio
    async def test_update_only_sends_set_fields(self) -> None:
        handler, mock_db = self._make_handler()
        factory = self.make_record_factory()
        entity_id = uuid.uuid4()
        items = [{"id": entity_id, **self._get_partial_update_payload()}]
        mock_db.bulk_update = AsyncMock(return_value=[factory(entity_id=entity_id)])

        await handler.update(items, ORGANIZATION_ID, USER_ID)

        call_kwargs = mock_db.bulk_update.call_args
        assert call_kwargs.args[0] is self.entity_model
        items_arg = call_kwargs.args[1]
        update_fields = self._get_partial_update_payload()
        for field in update_fields:
            assert field in items_arg[0]

    @pytest.mark.asyncio
    async def test_update_propagates_record_not_found(self) -> None:
        handler, mock_db = self._make_handler()
        mock_db.bulk_update = AsyncMock(side_effect=RecordNotFoundException(message="Not found"))

        with pytest.raises(RecordNotFoundException):
            await handler.update([{"id": uuid.uuid4(), **self._get_update_payload()}], ORGANIZATION_ID, USER_ID)

    @pytest.mark.asyncio
    async def test_update_multiple_entities(self) -> None:
        handler, mock_db = self._make_handler()
        factory = self.make_record_factory()
        entity_ids = [uuid.uuid4(), uuid.uuid4(), uuid.uuid4()]
        items = [{"id": eid, **self._get_update_payload()} for eid in entity_ids]
        records = [factory(entity_id=eid) for eid in entity_ids]
        mock_db.bulk_update = AsyncMock(return_value=records)

        results = await handler.update(items, ORGANIZATION_ID, USER_ID)

        assert len(results) == 3
        assert all(isinstance(r, self.response_model) for r in results)
        call_kwargs = mock_db.bulk_update.call_args
        items_arg = call_kwargs.args[1]
        assert len(items_arg) == 3

    # ---------------------------------------------------------------------------
    # delete
    # ---------------------------------------------------------------------------

    @pytest.mark.asyncio
    async def test_delete_returns_archived_response(self) -> None:
        handler, mock_db = self._make_handler()
        factory = self.make_record_factory()
        entity_id = uuid.uuid4()
        archived_record = factory(entity_id=entity_id, archived=True)
        mock_db.bulk_delete = AsyncMock(return_value=[archived_record])

        results = await handler.delete([entity_id], ORGANIZATION_ID, USER_ID)

        assert len(results) == 1
        assert isinstance(results[0], self.response_model)

    @pytest.mark.asyncio
    async def test_delete_calls_db_with_correct_args(self) -> None:
        handler, mock_db = self._make_handler()
        factory = self.make_record_factory()
        entity_id = uuid.uuid4()
        mock_db.bulk_delete = AsyncMock(return_value=[factory(entity_id=entity_id, archived=True)])

        await handler.delete([entity_id], ORGANIZATION_ID, USER_ID)

        mock_db.bulk_delete.assert_awaited_once_with(self.entity_model, [entity_id], ORGANIZATION_ID, USER_ID)

    @pytest.mark.asyncio
    async def test_delete_propagates_record_not_found(self) -> None:
        handler, mock_db = self._make_handler()
        mock_db.bulk_delete = AsyncMock(side_effect=RecordNotFoundException(message="Not found"))

        with pytest.raises(RecordNotFoundException):
            await handler.delete([uuid.uuid4()], ORGANIZATION_ID, USER_ID)

    @pytest.mark.asyncio
    async def test_delete_multiple_entities(self) -> None:
        handler, mock_db = self._make_handler()
        factory = self.make_record_factory()
        entity_ids = [uuid.uuid4(), uuid.uuid4(), uuid.uuid4()]
        records = [factory(entity_id=eid, archived=True) for eid in entity_ids]
        mock_db.bulk_delete = AsyncMock(return_value=records)

        results = await handler.delete(entity_ids, ORGANIZATION_ID, USER_ID)

        assert len(results) == 3
        assert all(isinstance(r, self.response_model) for r in results)
        mock_db.bulk_delete.assert_awaited_once_with(self.entity_model, entity_ids, ORGANIZATION_ID, USER_ID)

    # ---------------------------------------------------------------------------
    # get_history
    # ---------------------------------------------------------------------------

    @pytest.mark.asyncio
    async def test_get_history_returns_raw_records(self) -> None:
        handler, mock_db = self._make_handler()
        factory = self.make_record_factory()
        records = [factory(), factory()]
        mock_db.list_history = AsyncMock(return_value=records)

        result = await handler.get_history(ORGANIZATION_ID)

        mock_db.list_history.assert_awaited_once_with(
            self.history_model, ORGANIZATION_ID, limit=100, offset=0, entity_ids=None
        )
        assert result == records

    @pytest.mark.asyncio
    async def test_get_history_passes_pagination_args(self) -> None:
        handler, mock_db = self._make_handler()
        mock_db.list_history = AsyncMock(return_value=[])

        await handler.get_history(ORGANIZATION_ID, limit=25, offset=50)

        mock_db.list_history.assert_awaited_once_with(
            self.history_model, ORGANIZATION_ID, limit=25, offset=50, entity_ids=None
        )

    @pytest.mark.asyncio
    async def test_get_history_returns_empty_list_when_no_records(self) -> None:
        handler, mock_db = self._make_handler()
        mock_db.list_history = AsyncMock(return_value=[])

        result = await handler.get_history(ORGANIZATION_ID)

        assert result == []

    @pytest.mark.asyncio
    async def test_get_history_with_entity_ids(self) -> None:
        handler, mock_db = self._make_handler()
        entity_ids = [uuid.uuid4(), uuid.uuid4()]
        mock_db.list_history = AsyncMock(return_value=[])

        await handler.get_history(ORGANIZATION_ID, entity_ids=entity_ids)

        mock_db.list_history.assert_awaited_once_with(
            self.history_model, ORGANIZATION_ID, limit=100, offset=0, entity_ids=entity_ids
        )

    # ---------------------------------------------------------------------------
    # Helpers for subclasses
    # ---------------------------------------------------------------------------

    @abstractmethod
    def _get_create_payload(self) -> dict[str, Any]:
        """Return a dict of fields for creating an entity."""
        ...

    @abstractmethod
    def _get_update_payload(self) -> dict[str, Any]:
        """Return a dict of fields for updating an entity."""
        ...

    @abstractmethod
    def _get_partial_update_payload(self) -> dict[str, Any]:
        """Return a dict with a subset of update fields."""
        ...
