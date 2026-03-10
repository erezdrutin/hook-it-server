"""Unit tests for services/hook_core/entities/products/handler.py.

All database interactions are mocked at the DatabaseClient boundary so that
handler business logic can be verified without a live database connection.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

from common.core_entity.test_handler import NOW, ORGANIZATION_ID, USER_ID, BaseEntityHandlerTest
from services.hook_core.entities.products.handler import ProductHandler
from services.hook_core.entities.products.models import (
    Product,
    ProductCreate,
    ProductHistory,
    ProductResponse,
    ProductSource,
    ProductStatus,
    ProductUpdate,
)


class TestProductHandler(BaseEntityHandlerTest):
    handler_class = ProductHandler
    entity_model = Product
    history_model = ProductHistory
    response_model = ProductResponse
    create_model = ProductCreate
    update_model = ProductUpdate

    def make_record_factory(self) -> Callable[..., SimpleNamespace]:
        def factory(
            entity_id: uuid.UUID | None = None,
            name: str = "Widget",
            source: ProductSource = ProductSource.Manual,
            status: ProductStatus = ProductStatus.Active,
            archived: bool = False,
        ) -> SimpleNamespace:
            return SimpleNamespace(
                id=entity_id or uuid.uuid4(),
                source=source,
                source_id=None,
                name=name,
                sku="WGT-001",
                description=None,
                status=ProductStatus.Archived if archived else status,
                brand=None,
                tags=None,
                image_url=None,
                organization_id=ORGANIZATION_ID,
                created_by=USER_ID,
                created_at=NOW,
                modified_by=USER_ID,
                modified_at=NOW,
            )

        return factory

    def _get_create_payload(self) -> dict[str, Any]:
        return {"name": "New Widget", "sku": "NW-001"}

    def _get_update_payload(self) -> dict[str, Any]:
        return {"name": "Updated Widget"}

    def _get_partial_update_payload(self) -> dict[str, Any]:
        return {"sku": "UPD-001"}
