from common.core_entity.enums import TaskType

# Lazy imports to avoid circular dependencies
TASK_HANDLER_REGISTRY: dict[TaskType, callable] = {}


def register_handlers():
    """Called after all handlers are initialized (in init_all_handlers)."""
    from services.hook_core.entities.accounts.router import get_handler as get_accounts
    from services.hook_core.entities.assets.router import get_handler as get_assets
    from services.hook_core.entities.integrations.router import get_handler as get_integrations
    from services.hook_core.entities.licenses.router import get_handler as get_licenses
    from services.hook_core.entities.locations.router import get_handler as get_locations
    from services.hook_core.entities.onboarding_templates.router import get_handler as get_templates
    from services.hook_core.entities.products.router import get_handler as get_products
    from services.hook_core.entities.shipments.router import get_handler as get_shipments
    from services.hook_core.entities.sites.router import get_handler as get_sites
    from services.hook_core.entities.storages.router import get_handler as get_storages
    from services.hook_core.entities.suppliers.router import get_handler as get_suppliers

    TASK_HANDLER_REGISTRY.update(
        {
            TaskType.ASSET: get_assets,
            TaskType.ACCOUNT: get_accounts,
            TaskType.PRODUCT: get_products,
            TaskType.SUPPLIER: get_suppliers,
            TaskType.SITE: get_sites,
            TaskType.LOCATION: get_locations,
            TaskType.STORAGE: get_storages,
            TaskType.SHIPMENT: get_shipments,
            TaskType.LICENSE: get_licenses,
            TaskType.INTEGRATION: get_integrations,
            TaskType.TEMPLATE: get_templates,
        }
    )
