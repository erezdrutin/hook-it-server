from __future__ import annotations

from typing import TYPE_CHECKING

from common.core_entity.enums import TaskType
from common.core_entity.handler import AbstractEntityHandler
from services.hook_core.entities.sites.changelog_engine import SiteChangelogEngine
from services.hook_core.entities.sites.models import Site, SiteHistory, SiteResponse

if TYPE_CHECKING:
    from common.async_sqlalchemy_client.client import DatabaseClient
    from common.core_entity.changelog import ChangelogEngine


class SiteHandler(AbstractEntityHandler):
    task_type = TaskType.SITE
    entity_model = Site
    history_model = SiteHistory
    response_model = SiteResponse

    def __init__(self, db_client: DatabaseClient) -> None:
        super().__init__(db_client)

    def _create_changelog_engine(self) -> ChangelogEngine:
        return SiteChangelogEngine()
