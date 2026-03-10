from __future__ import annotations

from typing import TYPE_CHECKING

from common.core_entity.enums import TaskType
from common.core_entity.handler import AbstractEntityHandler
from services.hook_core.entities.assets.changelog_engine import AssetChangelogEngine
from services.hook_core.entities.assets.models import Asset, AssetHistory, AssetResponse

if TYPE_CHECKING:
    from common.core_entity.changelog import ChangelogEngine


class AssetHandler(AbstractEntityHandler):
    task_type = TaskType.ASSET
    entity_model = Asset
    history_model = AssetHistory
    response_model = AssetResponse

    def _create_changelog_engine(self) -> ChangelogEngine:
        return AssetChangelogEngine()
