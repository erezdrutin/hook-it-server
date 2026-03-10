"""Unit tests for services/hook_core/entities/locations/handler.py.

All database interactions are mocked at the DatabaseClient boundary so that
handler business logic can be verified without a live database connection.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

from common.core_entity.test_handler import NOW, ORGANIZATION_ID, USER_ID, BaseEntityHandlerTest
from services.hook_core.entities.locations.handler import LocationHandler
from services.hook_core.entities.locations.models import (
    Location,
    LocationCreate,
    LocationHistory,
    LocationResponse,
    LocationStatus,
    LocationUpdate,
)


class TestLocationHandler(BaseEntityHandlerTest):
    handler_class = LocationHandler
    entity_model = Location
    history_model = LocationHistory
    response_model = LocationResponse
    create_model = LocationCreate
    update_model = LocationUpdate

    def make_record_factory(self) -> Callable[..., SimpleNamespace]:
        def factory(
            entity_id: uuid.UUID | None = None,
            name: str = "Main Warehouse",
            status: LocationStatus = LocationStatus.Active,
            archived: bool = False,
        ) -> SimpleNamespace:
            return SimpleNamespace(
                id=entity_id or uuid.uuid4(),
                site_id=uuid.uuid4(),
                name=name,
                address="123 Storage Ave",
                status=LocationStatus.Archived if archived else status,
                tags=["warehouse", "storage"],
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
        return {"site_id": uuid.uuid4(), "name": "Loading Dock A"}

    def _get_update_payload(self) -> dict[str, Any]:
        return {"name": "Renamed Location"}

    def _get_partial_update_payload(self) -> dict[str, Any]:
        return {"address": "456 New Address St"}
