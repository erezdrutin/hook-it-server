from fastapi import APIRouter  # noqa: I001
from services.hook_core.entities.organizations.models import Organization, OrganizationMembership  # noqa: F401 — must be imported before any entity using OrganizationMixin FK
from common.async_sqlalchemy_client import DatabaseClient
from services.hook_core.entities.accounts import init_handler as init_accounts
from services.hook_core.entities.accounts import router as accounts_router
from services.hook_core.entities.assets import init_handler as init_assets
from services.hook_core.entities.assets import router as assets_router
from services.hook_core.entities.events import init_handler as init_events
from services.hook_core.entities.events import router as events_router
from services.hook_core.entities.integrations import init_handler as init_integrations
from services.hook_core.entities.integrations import router as entity_integrations_router
from services.hook_core.entities.licenses import init_handler as init_licenses
from services.hook_core.entities.licenses import router as licenses_router
from services.hook_core.entities.locations import init_handler as init_locations
from services.hook_core.entities.locations import router as locations_router
from services.hook_core.entities.onboarding_templates import init_handler as init_templates
from services.hook_core.entities.onboarding_templates import router as onboarding_templates_router
from services.hook_core.entities.products import init_handler as init_products
from services.hook_core.entities.products import router as products_router
from services.hook_core.entities.shipments import init_handler as init_shipments
from services.hook_core.entities.shipments import router as shipments_router
from services.hook_core.entities.sites import init_handler as init_sites
from services.hook_core.entities.sites import router as sites_router
from services.hook_core.entities.storages import init_handler as init_storages
from services.hook_core.entities.storages import router as storages_router
from services.hook_core.entities.suppliers import init_handler as init_suppliers
from services.hook_core.entities.suppliers import router as suppliers_router
from services.hook_core.entities.tasks import init_handler as init_tasks
from services.hook_core.entities.tasks import router as tasks_router
from services.hook_core.entities.tasks.registry import register_handlers


def init_all_handlers(db_client: DatabaseClient) -> None:
    init_accounts(db_client)
    init_products(db_client)
    init_assets(db_client)
    init_suppliers(db_client)
    init_sites(db_client)
    init_locations(db_client)
    init_storages(db_client)
    init_shipments(db_client)
    init_licenses(db_client)
    init_integrations(db_client)
    init_events(db_client)
    init_tasks(db_client)
    init_templates(db_client)
    register_handlers()


router = APIRouter()

router.include_router(router=accounts_router, prefix="/accounts", tags=["Accounts"])
router.include_router(router=products_router, prefix="/products", tags=["Products"])
router.include_router(router=assets_router, prefix="/assets", tags=["Assets"])
router.include_router(router=suppliers_router, prefix="/suppliers", tags=["Suppliers"])
router.include_router(router=sites_router, prefix="/sites", tags=["Sites"])
router.include_router(router=locations_router, prefix="/locations", tags=["Locations"])
router.include_router(router=storages_router, prefix="/storages", tags=["Storages"])
router.include_router(router=shipments_router, prefix="/shipments", tags=["Shipments"])
router.include_router(router=licenses_router, prefix="/licenses", tags=["Licenses"])
router.include_router(router=entity_integrations_router, prefix="/integrations", tags=["Entity Integrations"])
router.include_router(router=events_router, prefix="/events", tags=["Events"])
router.include_router(router=tasks_router, prefix="/tasks", tags=["Tasks"])
router.include_router(router=onboarding_templates_router, prefix="/templates", tags=["Templates"])
