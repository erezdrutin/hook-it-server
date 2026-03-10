from fastapi import APIRouter
from fastapi_utils.cbv import cbv

from services.hook_core.integrations.dep.models import DepSerial
from services.hook_core.integrations.dep.provider import DepProvider
from services.hook_core.settings import settings

router = APIRouter()
DEP_PROVIDER = DepProvider(project_id=settings.gcp_dep_project_id)


@cbv(router)
class DepView:
    @router.get("/serials", response_model=list[DepSerial])
    async def get_customer_serials(self, customer_dep: str) -> list[DepSerial]:
        return await DEP_PROVIDER.get_customer_serials(customer_dep)
