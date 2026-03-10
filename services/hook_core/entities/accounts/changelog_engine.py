from common.core_entity.changelog import ChangelogEngine, FieldDiff
from services.hook_core.entities.accounts.models import AccountHistory


class AccountChangelogEngine(ChangelogEngine):
    def __init__(self) -> None:
        super().__init__(entity_name="Account", entity_model=AccountHistory)

    def _build_field_summary(self, diff: FieldDiff) -> str:
        return self._default_field_summary(diff)
