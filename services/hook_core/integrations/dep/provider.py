from common.async_bigquery_client.client import AsyncBigQueryClient
from common.async_http_client.models import SessionObjectModel
from services.hook_core.integrations.dep.models import DepSerial
from services.hook_core.integrations.dep.queries import get_customer_serials_query

SESSION_OBJECT = SessionObjectModel(session_id="dep")


class DepProvider:
    def __init__(self, project_id: str):
        self.client = AsyncBigQueryClient(project_id=project_id, session_object=SESSION_OBJECT)

    async def get_customer_serials(self, customer_dep: str) -> list[DepSerial]:
        query = get_customer_serials_query(customer_dep)
        return await self.client.run_query_to_models(query=query, model=DepSerial)
