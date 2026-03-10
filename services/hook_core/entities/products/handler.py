from __future__ import annotations

from typing import TYPE_CHECKING

from common.core_entity.enums import TaskType
from common.core_entity.handler import AbstractEntityHandler
from services.hook_core.entities.products.changelog_engine import ProductChangelogEngine
from services.hook_core.entities.products.models import Product, ProductHistory, ProductResponse

if TYPE_CHECKING:
    from common.core_entity.changelog import ChangelogEngine


class ProductHandler(AbstractEntityHandler):
    task_type = TaskType.PRODUCT
    entity_model = Product
    history_model = ProductHistory
    response_model = ProductResponse

    def _create_changelog_engine(self) -> ChangelogEngine:
        return ProductChangelogEngine()
