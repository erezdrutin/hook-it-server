"""Unit tests for services/hook_core/entities/storages/handler.py.

All database interactions are mocked at the DatabaseClient boundary so that
handler business logic can be verified without a live database connection.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

from common.core_entity.test_handler import NOW, ORGANIZATION_ID, USER_ID, BaseEntityHandlerTest
from services.hook_core.entities.storages.handler import StorageHandler
from services.hook_core.entities.storages.models import (
    Storage,
    StorageCreate,
    StorageHistory,
    StorageResponse,
    StorageStatus,
    StorageUpdate,
)


class TestStorageHandler(BaseEntityHandlerTest):
    handler_class = StorageHandler
    entity_model = Storage
    history_model = StorageHistory
    response_model = StorageResponse
    create_model = StorageCreate
    update_model = StorageUpdate

    def make_record_factory(self) -> Callable[..., SimpleNamespace]:
        def factory(
            entity_id: uuid.UUID | None = None,
            site_id: uuid.UUID | None = None,
            name: str = "Main Storage",
            status: StorageStatus = StorageStatus.Active,
            archived: bool = False,
        ) -> SimpleNamespace:
            return SimpleNamespace(
                id=entity_id or uuid.uuid4(),
                site_id=site_id or uuid.uuid4(),
                name=name,
                address="123 Warehouse Lane",
                status=StorageStatus.Archived if archived else status,
                tags=["warehouse", "main"],
                image_url=None,
                notes=None,
                organization_id=ORGANIZATION_ID,
                created_by=USER_ID,
                created_at=NOW,
                modified_by=USER_ID,
                modified_at=NOW,
            )

        return factory

    def _get_create_payload(self) -> dict[str, Any]:
        return {"site_id": uuid.uuid4(), "name": "New Storage"}

    def _get_update_payload(self) -> dict[str, Any]:
        return {"name": "Updated Storage"}

    def _get_partial_update_payload(self) -> dict[str, Any]:
        return {"address": "456 New Address"}
