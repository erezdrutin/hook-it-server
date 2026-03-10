from __future__ import annotations

from typing import TYPE_CHECKING

from common.core_entity.enums import TaskType
from common.core_entity.handler import AbstractEntityHandler
from services.hook_core.entities.shipments.changelog_engine import ShipmentChangelogEngine
from services.hook_core.entities.shipments.models import Shipment, ShipmentHistory, ShipmentResponse

if TYPE_CHECKING:
    from common.core_entity.changelog import ChangelogEngine


class ShipmentHandler(AbstractEntityHandler):
    """Orchestrates CRUD and bulk operations on :class:`Shipment` records.

    All database interactions are delegated to :class:`DatabaseClient`.
    This class is intentionally unaware of HTTP concerns.
    """

    task_type = TaskType.SHIPMENT
    entity_model = Shipment
    history_model = ShipmentHistory
    response_model = ShipmentResponse

    def _create_changelog_engine(self) -> ChangelogEngine:
        return ShipmentChangelogEngine()
