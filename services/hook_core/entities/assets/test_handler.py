"""Unit tests for services/hook_core/entities/assets/handler.py.

All database interactions are mocked at the DatabaseClient boundary so that
handler business logic can be verified without a live database connection.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

from common.core_entity.test_handler import NOW, ORGANIZATION_ID, USER_ID, BaseEntityHandlerTest
from services.hook_core.entities.assets.handler import AssetHandler
from services.hook_core.entities.assets.models import (
    Asset,
    AssetCreate,
    AssetHistory,
    AssetResponse,
    AssetSource,
    AssetStatus,
    AssetUpdate,
)


class TestAssetHandler(BaseEntityHandlerTest):
    handler_class = AssetHandler
    entity_model = Asset
    history_model = AssetHistory
    response_model = AssetResponse
    create_model = AssetCreate
    update_model = AssetUpdate

    def make_record_factory(self) -> Callable[..., SimpleNamespace]:
        def factory(
            entity_id: uuid.UUID | None = None,
            source: AssetSource = AssetSource.Manual,
            status: AssetStatus = AssetStatus.Storage,
            archived: bool = False,
        ) -> SimpleNamespace:
            return SimpleNamespace(
                id=entity_id or uuid.uuid4(),
                product_id=uuid.uuid4(),
                supplier_id=uuid.uuid4(),
                shipment_id=uuid.uuid4(),
                source=source,
                source_id=None,
                serial="SN-12345",
                cost=1000.0,
                tags=["laptop", "office"],
                status=AssetStatus.Archived if archived else status,
                site_id=None,
                location_id=None,
                storage_id=None,
                checkin_date=None,
                account_id=None,
                checkout_date=None,
                image_url=None,
                warranties=None,
                organization_id=ORGANIZATION_ID,
                created_by=USER_ID,
                created_at=NOW,
                modified_by=USER_ID,
                modified_at=NOW,
            )

        return factory

    def _get_create_payload(self) -> dict[str, Any]:
        return {
            "product_id": uuid.uuid4(),
            "supplier_id": uuid.uuid4(),
            "shipment_id": uuid.uuid4(),
            "serial": "SN-001",
        }

    def _get_update_payload(self) -> dict[str, Any]:
        return {"serial": "SN-updated", "cost": 1500.0}

    def _get_partial_update_payload(self) -> dict[str, Any]:
        return {"status": AssetStatus.Office}
