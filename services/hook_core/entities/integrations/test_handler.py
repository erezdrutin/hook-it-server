"""Unit tests for services/hook_core/entities/integrations/handler.py.

All database interactions are mocked at the DatabaseClient boundary so that
handler business logic can be verified without a live database connection.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

from common.core_entity.test_handler import NOW, ORGANIZATION_ID, USER_ID, BaseEntityHandlerTest
from services.hook_core.entities.integrations.handler import IntegrationHandler
from services.hook_core.entities.integrations.models import (
    Integration,
    IntegrationCreate,
    IntegrationHistory,
    IntegrationResponse,
    IntegrationStatus,
    IntegrationUpdate,
)


class TestIntegrationHandler(BaseEntityHandlerTest):
    handler_class = IntegrationHandler
    entity_model = Integration
    history_model = IntegrationHistory
    response_model = IntegrationResponse
    create_model = IntegrationCreate
    update_model = IntegrationUpdate

    def make_record_factory(self) -> Callable[..., SimpleNamespace]:
        def factory(
            entity_id: uuid.UUID | None = None,
            provider_id: str = "provider-abc",
            status: IntegrationStatus = IntegrationStatus.Active,
            archived: bool = False,
        ) -> SimpleNamespace:
            return SimpleNamespace(
                id=entity_id or uuid.uuid4(),
                provider_id=provider_id,
                connection_id="conn-123",
                status=IntegrationStatus.Archived if archived else status,
                integration_metadata={"region": "us-east-1"},
                organization_id=ORGANIZATION_ID,
                created_by=USER_ID,
                created_at=NOW,
                modified_by=USER_ID,
                modified_at=NOW,
            )

        return factory

    def _get_create_payload(self) -> dict[str, Any]:
        return {"provider_id": "new-provider", "connection_id": "new-conn"}

    def _get_update_payload(self) -> dict[str, Any]:
        return {"status": IntegrationStatus.Disabled}

    def _get_partial_update_payload(self) -> dict[str, Any]:
        return {"connection_id": "updated-conn"}
