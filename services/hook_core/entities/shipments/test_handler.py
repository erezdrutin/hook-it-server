"""Unit tests for services/hook_core/entities/shipments/handler.py.

All database interactions are mocked at the DatabaseClient boundary so that
handler business logic can be verified without a live database connection.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

from common.core_entity.test_handler import NOW, ORGANIZATION_ID, USER_ID, BaseEntityHandlerTest
from services.hook_core.entities.shipments.handler import ShipmentHandler
from services.hook_core.entities.shipments.models import (
    Shipment,
    ShipmentCreate,
    ShipmentHistory,
    ShipmentResponse,
    ShipmentStatus,
    ShipmentUpdate,
)


class TestShipmentHandler(BaseEntityHandlerTest):
    handler_class = ShipmentHandler
    entity_model = Shipment
    history_model = ShipmentHistory
    response_model = ShipmentResponse
    create_model = ShipmentCreate
    update_model = ShipmentUpdate

    def make_record_factory(self) -> Callable[..., SimpleNamespace]:
        def factory(
            entity_id: uuid.UUID | None = None,
            shipment_number: str = "SHP-001",
            status: ShipmentStatus = ShipmentStatus.Active,
            archived: bool = False,
        ) -> SimpleNamespace:
            return SimpleNamespace(
                id=entity_id or uuid.uuid4(),
                shipment_number=shipment_number,
                date=NOW,
                site_id=uuid.uuid4(),
                supplier_id=uuid.uuid4(),
                receiver_id=None,
                image_url=None,
                notes=None,
                tags=None,
                status=ShipmentStatus.Archived if archived else status,
                organization_id=ORGANIZATION_ID,
                created_by=USER_ID,
                created_at=NOW,
                modified_by=USER_ID,
                modified_at=NOW,
            )

        return factory

    def _get_create_payload(self) -> dict[str, Any]:
        return {"date": NOW, "site_id": uuid.uuid4(), "supplier_id": uuid.uuid4()}

    def _get_update_payload(self) -> dict[str, Any]:
        return {"notes": "Updated notes"}

    def _get_partial_update_payload(self) -> dict[str, Any]:
        return {"shipment_number": "SHP-002"}
