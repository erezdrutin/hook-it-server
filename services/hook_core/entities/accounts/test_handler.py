"""Unit tests for services/hook_core/entities/accounts/handler.py.

All database interactions are mocked at the DatabaseClient boundary so that
handler business logic can be verified without a live database connection.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

from common.core_entity.test_handler import NOW, ORGANIZATION_ID, USER_ID, BaseEntityHandlerTest
from services.hook_core.entities.accounts.handler import AccountHandler
from services.hook_core.entities.accounts.models import (
    Account,
    AccountCreate,
    AccountHistory,
    AccountResponse,
    AccountSource,
    AccountStatus,
    AccountUpdate,
)


class TestAccountHandler(BaseEntityHandlerTest):
    handler_class = AccountHandler
    entity_model = Account
    history_model = AccountHistory
    response_model = AccountResponse
    create_model = AccountCreate
    update_model = AccountUpdate

    def make_record_factory(self) -> Callable[..., SimpleNamespace]:
        def factory(
            entity_id: uuid.UUID | None = None,
            source: AccountSource = AccountSource.Manual,
            status: AccountStatus = AccountStatus.Active,
            archived: bool = False,
        ) -> SimpleNamespace:
            return SimpleNamespace(
                id=entity_id or uuid.uuid4(),
                source=source,
                source_id=None,
                status=AccountStatus.Archived if archived else status,
                full_name="Jane Doe",
                phone=None,
                email="jane@example.com",
                tags=None,
                department=None,
                image_url=None,
                organization_id=ORGANIZATION_ID,
                created_by=USER_ID,
                created_at=NOW,
                modified_by=USER_ID,
                modified_at=NOW,
            )

        return factory

    def _get_create_payload(self) -> dict[str, Any]:
        return {"full_name": "John Smith", "email": "john@example.com"}

    def _get_update_payload(self) -> dict[str, Any]:
        return {"full_name": "Updated Name"}

    def _get_partial_update_payload(self) -> dict[str, Any]:
        return {"department": "Engineering"}
