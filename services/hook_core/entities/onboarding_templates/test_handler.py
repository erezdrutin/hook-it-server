"""Unit tests for services/hook_core/entities/onboarding_templates/handler.py.

All database interactions are mocked at the DatabaseClient boundary so that
handler business logic can be verified without a live database connection.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

from common.core_entity.test_handler import NOW, ORGANIZATION_ID, USER_ID, BaseEntityHandlerTest
from services.hook_core.entities.onboarding_templates.handler import TemplateHandler
from services.hook_core.entities.onboarding_templates.models import (
    Template,
    TemplateCreate,
    TemplateHistory,
    TemplateResponse,
    TemplateStatus,
    TemplateType,
    TemplateUpdate,
)


class TestTemplateHandler(BaseEntityHandlerTest):
    handler_class = TemplateHandler
    entity_model = Template
    history_model = TemplateHistory
    response_model = TemplateResponse
    create_model = TemplateCreate
    update_model = TemplateUpdate

    def make_record_factory(self) -> Callable[..., SimpleNamespace]:
        def factory(
            entity_id: uuid.UUID | None = None,
            name: str = "Default Template",
            template_type: TemplateType = TemplateType.onboarding,
            status: TemplateStatus = TemplateStatus.Active,
            archived: bool = False,
        ) -> SimpleNamespace:
            return SimpleNamespace(
                id=entity_id or uuid.uuid4(),
                name=name,
                description="Test template description",
                template_type=template_type,
                tags=["test", "template"],
                items=[{"task": "Complete setup", "required": True}],
                status=TemplateStatus.Archived if archived else status,
                organization_id=ORGANIZATION_ID,
                created_by=USER_ID,
                created_at=NOW,
                modified_by=USER_ID,
                modified_at=NOW,
            )

        return factory

    def _get_create_payload(self) -> dict[str, Any]:
        return {"name": "New Template", "template_type": TemplateType.onboarding}

    def _get_update_payload(self) -> dict[str, Any]:
        return {"name": "Updated Template", "description": "Updated description"}

    def _get_partial_update_payload(self) -> dict[str, Any]:
        return {"status": TemplateStatus.Archived}
