from __future__ import annotations

from typing import TYPE_CHECKING

from common.core_entity.enums import TaskType
from common.core_entity.handler import AbstractEntityHandler
from services.hook_core.entities.accounts.changelog_engine import AccountChangelogEngine
from services.hook_core.entities.accounts.models import Account, AccountHistory, AccountResponse

if TYPE_CHECKING:
    from common.core_entity.changelog import ChangelogEngine


class AccountHandler(AbstractEntityHandler):
    task_type = TaskType.ACCOUNT
    entity_model = Account
    history_model = AccountHistory
    response_model = AccountResponse

    def _create_changelog_engine(self) -> ChangelogEngine:
        return AccountChangelogEngine()
