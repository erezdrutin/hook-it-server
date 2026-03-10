from common.async_http_client.models import SessionObjectModel
from common.async_priority_client.client import PriorityRestClient
from common.async_priority_client.models import PriorityCustomerSerial

SESSION_OBJECT = SessionObjectModel(session_id="priority")


class PriorityProvider:
    def __init__(self, api_key: str):
        self.client = PriorityRestClient(session_object=SESSION_OBJECT, basic_auth_key=api_key)

    async def get_customer_serials(self, customer_id: str) -> list[PriorityCustomerSerial]:
        return await self.client.get_customer_serials(customer_id)
