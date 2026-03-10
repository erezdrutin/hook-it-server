from __future__ import annotations

from typing import TYPE_CHECKING

from common.core_entity.enums import TaskType
from common.core_entity.handler import AbstractEntityHandler
from services.hook_core.entities.integrations.changelog_engine import IntegrationChangelogEngine
from services.hook_core.entities.integrations.models import Integration, IntegrationHistory, IntegrationResponse

if TYPE_CHECKING:
    from common.core_entity.changelog import ChangelogEngine


class IntegrationHandler(AbstractEntityHandler):
    """Orchestrates CRUD and bulk operations on :class:`Integration` records.

    All database interactions are delegated to :class:`DatabaseClient`.
    This class is intentionally unaware of HTTP concerns.
    """

    task_type = TaskType.INTEGRATION
    entity_model = Integration
    history_model = IntegrationHistory
    response_model = IntegrationResponse

    def _create_changelog_engine(self) -> ChangelogEngine:
        return IntegrationChangelogEngine()
