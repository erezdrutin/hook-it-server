from common.core_entity.changelog import ChangelogEngine, FieldDiff
from services.hook_core.entities.storages.models import StorageHistory


class StorageChangelogEngine(ChangelogEngine):
    def __init__(self) -> None:
        super().__init__(entity_name="Storage", entity_model=StorageHistory)

    def _build_field_summary(self, diff: FieldDiff) -> str:
        return self._default_field_summary(diff)
