from __future__ import annotations

from typing import TYPE_CHECKING

from common.core_entity.enums import TaskType
from common.core_entity.handler import AbstractEntityHandler
from services.hook_core.entities.onboarding_templates.changelog_engine import TemplateChangelogEngine
from services.hook_core.entities.onboarding_templates.models import Template, TemplateHistory, TemplateResponse

if TYPE_CHECKING:
    from common.async_sqlalchemy_client.client import DatabaseClient
    from common.core_entity.changelog import ChangelogEngine


class TemplateHandler(AbstractEntityHandler):
    task_type = TaskType.TEMPLATE
    entity_model = Template
    history_model = TemplateHistory
    response_model = TemplateResponse

    def __init__(self, db_client: DatabaseClient) -> None:
        super().__init__(db_client)

    def _create_changelog_engine(self) -> ChangelogEngine:
        return TemplateChangelogEngine()
