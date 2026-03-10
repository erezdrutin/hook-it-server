from abc import ABC, abstractmethod

from services.hook_core.integrations.common.models import AssetResponse, AssetsResponse, NotificationResponse


class AssetProvider(ABC):
    @abstractmethod
    async def get_assets(self) -> AssetsResponse:
        pass

    @abstractmethod
    async def get_asset(self, asset_id: str) -> AssetResponse:
        pass


class NotificationProvider(ABC):
    @abstractmethod
    async def send_channel_message(self, connection_id: str, channel: str, message: str) -> NotificationResponse:
        pass

    @abstractmethod
    async def send_user_message(self, connection_id: str, user_id: str, message: str) -> NotificationResponse:
        pass
