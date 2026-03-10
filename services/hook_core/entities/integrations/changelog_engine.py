from common.core_entity.changelog import ChangelogEngine, FieldDiff
from services.hook_core.entities.integrations.models import IntegrationHistory


class IntegrationChangelogEngine(ChangelogEngine):
    def __init__(self) -> None:
        super().__init__(entity_name="Integration", entity_model=IntegrationHistory)

    def _build_field_summary(self, diff: FieldDiff) -> str:
        return self._default_field_summary(diff)
