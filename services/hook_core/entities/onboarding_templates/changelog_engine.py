from common.core_entity.changelog import ChangelogEngine, FieldDiff
from services.hook_core.entities.onboarding_templates.models import TemplateHistory


class TemplateChangelogEngine(ChangelogEngine):
    def __init__(self) -> None:
        super().__init__(entity_name="Template", entity_model=TemplateHistory)

    def _build_field_summary(self, diff: FieldDiff) -> str:
        return self._default_field_summary(diff)
