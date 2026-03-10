"""Unit tests for services/core/sites/handler.py.

All database interactions are mocked at the DatabaseClient boundary so that
handler business logic can be verified without a live database connection.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

from common.core_entity.test_handler import NOW, ORGANIZATION_ID, USER_ID, BaseEntityHandlerTest
from services.hook_core.entities.sites.handler import SiteHandler
from services.hook_core.entities.sites.models import Site, SiteCreate, SiteHistory, SiteResponse, SiteStatus, SiteUpdate


class TestSiteHandler(BaseEntityHandlerTest):
    handler_class = SiteHandler
    entity_model = Site
    history_model = SiteHistory
    response_model = SiteResponse
    create_model = SiteCreate
    update_model = SiteUpdate

    def make_record_factory(self) -> Callable[..., SimpleNamespace]:
        def factory(
            entity_id: uuid.UUID | None = None,
            name: str = "Main Office",
            status: SiteStatus = SiteStatus.Active,
            archived: bool = False,
        ) -> SimpleNamespace:
            return SimpleNamespace(
                id=entity_id or uuid.uuid4(),
                name=name,
                address="1 Test St",
                country="Israel",
                city="Tel Aviv",
                status=SiteStatus.Archived if archived else status,
                tags=["office", "hq"],
                work_hours=["Mon-Fri 09:00-18:00"],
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
        return {"name": "Warehouse A", "city": "Haifa"}

    def _get_update_payload(self) -> dict[str, Any]:
        return {"name": "Renamed Site"}

    def _get_partial_update_payload(self) -> dict[str, Any]:
        return {"city": "Jerusalem"}
