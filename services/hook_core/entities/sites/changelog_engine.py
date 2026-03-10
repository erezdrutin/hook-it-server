from common.core_entity.changelog import ChangelogEngine, FieldDiff
from services.hook_core.entities.sites.models import SiteHistory


class SiteChangelogEngine(ChangelogEngine):
    def __init__(self) -> None:
        super().__init__(entity_name="Site", entity_model=SiteHistory)

    def _build_field_summary(self, diff: FieldDiff) -> str:
        return self._default_field_summary(diff)
