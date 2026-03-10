"""Unit tests for services/hook_core/entities/licenses/handler.py.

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

from common.async_sqlalchemy_client.exceptions import RecordNotFoundException
from common.core_entity.test_handler import NOW, ORGANIZATION_ID, USER_ID, BaseEntityHandlerTest
from services.hook_core.entities.licenses.handler import LicenseHandler
from services.hook_core.entities.licenses.models import (
    License,
    LicenseCreate,
    LicenseHistory,
    LicenseResponse,
    LicenseSource,
    LicenseStatus,
    LicenseUpdate,
)


class TestLicenseHandler(BaseEntityHandlerTest):
    handler_class = LicenseHandler
    entity_model = License
    history_model = LicenseHistory
    response_model = LicenseResponse
    create_model = LicenseCreate
    update_model = LicenseUpdate

    def _make_handler(self) -> tuple[Any, MagicMock]:
        """Override to properly mock bulk_update for license handler's custom delete."""
        mock_db_client = MagicMock()
        mock_db_client.bulk_update = AsyncMock()
        handler = self.handler_class(db_client=mock_db_client)
        return handler, mock_db_client

    def make_record_factory(self) -> Callable[..., SimpleNamespace]:
        def factory(
            entity_id: uuid.UUID | None = None,
            source: LicenseSource = LicenseSource.Manual,
            status: LicenseStatus = LicenseStatus.Active,
            archived: bool = False,
        ) -> SimpleNamespace:
            return SimpleNamespace(
                id=entity_id or uuid.uuid4(),
                source=source,
                product_id=uuid.uuid4(),
                account_id=uuid.uuid4(),
                status=LicenseStatus.Archived if archived else status,
                renewal_date=None,
                tags=None,
                organization_id=ORGANIZATION_ID,
                created_by=USER_ID,
                created_at=NOW,
                modified_by=USER_ID,
                modified_at=NOW,
            )

        return factory

    def _get_create_payload(self) -> dict[str, Any]:
        return {"product_id": uuid.uuid4(), "source": LicenseSource.Jamf}

    def _get_update_payload(self) -> dict[str, Any]:
        return {"source": LicenseSource.GoogleWorkspace}

    def _get_partial_update_payload(self) -> dict[str, Any]:
        return {"tags": ["updated"]}

    # Override base delete tests since LicenseHandler uses bulk_update instead of bulk_delete
    @pytest.mark.asyncio
    async def test_delete_returns_archived_response(self) -> None:
        handler, mock_db = self._make_handler()
        factory = self.make_record_factory()
        entity_id = uuid.uuid4()
        archived_record = factory(entity_id=entity_id, archived=True)
        mock_db.bulk_update.return_value = [archived_record]

        results = await handler.delete([entity_id], ORGANIZATION_ID, USER_ID)

        assert len(results) == 1
        assert isinstance(results[0], self.response_model)

    @pytest.mark.asyncio
    async def test_delete_calls_db_with_correct_args(self) -> None:
        handler, mock_db = self._make_handler()
        factory = self.make_record_factory()
        entity_id = uuid.uuid4()
        mock_db.bulk_update.return_value = [factory(entity_id=entity_id, archived=True)]

        await handler.delete([entity_id], ORGANIZATION_ID, USER_ID)

        expected_items = [{"id": entity_id, "status": "archived"}]
        mock_db.bulk_update.assert_awaited_once_with(self.entity_model, expected_items, ORGANIZATION_ID, USER_ID)

    @pytest.mark.asyncio
    async def test_delete_propagates_record_not_found(self) -> None:
        handler, mock_db = self._make_handler()
        mock_db.bulk_update.side_effect = RecordNotFoundException(message="Not found")

        with pytest.raises(RecordNotFoundException):
            await handler.delete([uuid.uuid4()], ORGANIZATION_ID, USER_ID)

    # Additional tests for multiple deletes
    @pytest.mark.asyncio
    async def test_delete_returns_list_of_archived_responses(self) -> None:
        handler, mock_db = self._make_handler()
        factory = self.make_record_factory()
        entity_ids = [uuid.uuid4(), uuid.uuid4()]
        records = [factory(entity_id=eid, archived=True) for eid in entity_ids]
        mock_db.bulk_update.return_value = records

        results = await handler.delete(entity_ids, ORGANIZATION_ID, USER_ID)

        assert len(results) == 2

    @pytest.mark.asyncio
    async def test_delete_multiple_calls_db_with_correct_args(self) -> None:
        handler, mock_db = self._make_handler()
        factory = self.make_record_factory()
        entity_ids = [uuid.uuid4(), uuid.uuid4()]
        mock_db.bulk_update.return_value = [factory(entity_id=eid, archived=True) for eid in entity_ids]

        await handler.delete(entity_ids, ORGANIZATION_ID, USER_ID)

        expected_items = [{"id": eid, "status": "archived"} for eid in entity_ids]
        mock_db.bulk_update.assert_awaited_once_with(self.entity_model, expected_items, ORGANIZATION_ID, USER_ID)

    @pytest.mark.asyncio
    async def test_delete_multiple_entities(self) -> None:
        handler, mock_db = self._make_handler()
        factory = self.make_record_factory()
        entity_ids = [uuid.uuid4(), uuid.uuid4(), uuid.uuid4()]
        records = [factory(entity_id=eid, archived=True) for eid in entity_ids]
        mock_db.bulk_update.return_value = records

        results = await handler.delete(entity_ids, ORGANIZATION_ID, USER_ID)

        assert len(results) == 3
        assert all(isinstance(r, self.response_model) for r in results)
