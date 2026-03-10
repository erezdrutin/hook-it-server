from common.core_entity.changelog import ChangelogEngine, FieldDiff
from services.hook_core.entities.licenses.models import LicenseHistory


class LicenseChangelogEngine(ChangelogEngine):
    def __init__(self) -> None:
        super().__init__(entity_name="License", entity_model=LicenseHistory)

    def _build_field_summary(self, diff: FieldDiff) -> str:
        return self._default_field_summary(diff)
