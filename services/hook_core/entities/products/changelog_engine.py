from common.core_entity.changelog import ChangelogEngine, FieldDiff
from services.hook_core.entities.products.models import ProductHistory


class ProductChangelogEngine(ChangelogEngine):
    def __init__(self) -> None:
        super().__init__(entity_name="Product", entity_model=ProductHistory)

    def _build_field_summary(self, diff: FieldDiff) -> str:
        return self._default_field_summary(diff)
