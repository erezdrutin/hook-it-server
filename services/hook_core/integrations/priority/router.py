from fastapi import APIRouter
from fastapi_utils.cbv import cbv

from common.async_priority_client.models import PriorityCustomerSerial
from services.hook_core.integrations.priority.provider import PriorityProvider
from services.hook_core.settings import settings

router = APIRouter()
PRIORITY_PROVIDER = PriorityProvider(api_key=settings.priority_api_key)


@cbv(router)
class PriorityView:
    @router.get("/serials", response_model=list[PriorityCustomerSerial])
    async def get_customer_serials(self, customer_id: str) -> list[PriorityCustomerSerial]:
        return await PRIORITY_PROVIDER.get_customer_serials(customer_id)
