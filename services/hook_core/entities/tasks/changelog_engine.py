from common.core_entity.changelog import ChangelogEngine, FieldDiff
from services.hook_core.entities.tasks.models import TaskHistory


class TaskChangelogEngine(ChangelogEngine):
    def __init__(self) -> None:
        super().__init__(entity_name="Task", entity_model=TaskHistory)

    def _build_field_summary(self, diff: FieldDiff) -> str:
        return self._default_field_summary(diff)
