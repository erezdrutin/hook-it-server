from common.core_entity.changelog import ChangelogEngine, FieldDiff
from services.hook_core.entities.suppliers.models import SupplierHistory


class SupplierChangelogEngine(ChangelogEngine):
    def __init__(self) -> None:
        super().__init__(entity_name="Supplier", entity_model=SupplierHistory)

    def _build_field_summary(self, diff: FieldDiff) -> str:
        return self._default_field_summary(diff)
