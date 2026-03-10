from common.core_entity.changelog import ChangelogEngine, FieldDiff
from services.hook_core.entities.locations.models import LocationHistory


class LocationChangelogEngine(ChangelogEngine):
    def __init__(self) -> None:
        super().__init__(entity_name="Location", entity_model=LocationHistory)

    def _build_field_summary(self, diff: FieldDiff) -> str:
        return self._default_field_summary(diff)
