from common.core_entity.changelog import ChangelogEngine, FieldDiff
from services.hook_core.entities.shipments.models import ShipmentHistory


class ShipmentChangelogEngine(ChangelogEngine):
    def __init__(self) -> None:
        super().__init__(entity_name="Shipment", entity_model=ShipmentHistory)

    def _build_field_summary(self, diff: FieldDiff) -> str:
        return self._default_field_summary(diff)
