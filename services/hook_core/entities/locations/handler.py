from __future__ import annotations

from typing import TYPE_CHECKING

from common.core_entity.enums import TaskType
from common.core_entity.handler import AbstractEntityHandler
from services.hook_core.entities.locations.changelog_engine import LocationChangelogEngine
from services.hook_core.entities.locations.models import Location, LocationHistory, LocationResponse

if TYPE_CHECKING:
    from common.core_entity.changelog import ChangelogEngine


class LocationHandler(AbstractEntityHandler):
    """Orchestrates CRUD and bulk operations on :class:`Location` records.

    All database interactions are delegated to :class:`DatabaseClient`.
    This class is intentionally unaware of HTTP concerns.
    """

    task_type = TaskType.LOCATION
    entity_model = Location
    history_model = LocationHistory
    response_model = LocationResponse

    def _create_changelog_engine(self) -> ChangelogEngine:
        return LocationChangelogEngine()
