"""Entity layer dependency management for seed/unseed operations.

Defines the order in which entities must be created (rollout) or deleted (rollback).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy.orm import DeclarativeMeta


def get_rollout_layers() -> list[list[type[DeclarativeMeta]]]:
    """Return entity layers in creation order (dependencies first)."""
    from services.hook_core.entities.accounts.models import Account
    from services.hook_core.entities.assets.models import Asset
    from services.hook_core.entities.events.models import Event
    from services.hook_core.entities.integrations.models import Integration
    from services.hook_core.entities.licenses.models import License
    from services.hook_core.entities.locations.models import Location
    from services.hook_core.entities.onboarding_templates.models import Template
    from services.hook_core.entities.products.models import Product
    from services.hook_core.entities.shipments.models import Shipment
    from services.hook_core.entities.sites.models import Site
    from services.hook_core.entities.storages.models import Storage
    from services.hook_core.entities.suppliers.models import Supplier
    from services.hook_core.entities.tasks.models import Task

    return [
        # Layer 1: no dependencies
        [Site, Supplier, Product, Account, Integration, Template],
        # Layer 2: depend on layer 1
        [Location, Storage, Shipment],
        # Layer 3: depend on layers 1+2
        [License, Asset],
        # Layer 4: no FK constraints
        [Event, Task],
    ]


def get_rollback_layers() -> list[list[type[DeclarativeMeta]]]:
    """Return entity layers in deletion order (reverse of rollout)."""
    return list(reversed(get_rollout_layers()))


def get_history_models() -> list[type[DeclarativeMeta]]:
    """Return all history models (no dependency order needed)."""
    from services.hook_core.entities.accounts.models import AccountHistory
    from services.hook_core.entities.assets.models import AssetHistory
    from services.hook_core.entities.integrations.models import IntegrationHistory
    from services.hook_core.entities.licenses.models import LicenseHistory
    from services.hook_core.entities.locations.models import LocationHistory
    from services.hook_core.entities.onboarding_templates.models import TemplateHistory
    from services.hook_core.entities.products.models import ProductHistory
    from services.hook_core.entities.shipments.models import ShipmentHistory
    from services.hook_core.entities.sites.models import SiteHistory
    from services.hook_core.entities.storages.models import StorageHistory
    from services.hook_core.entities.suppliers.models import SupplierHistory
    from services.hook_core.entities.tasks.models import TaskHistory

    return [
        AccountHistory,
        AssetHistory,
        IntegrationHistory,
        LicenseHistory,
        LocationHistory,
        TemplateHistory,
        ProductHistory,
        ShipmentHistory,
        SiteHistory,
        StorageHistory,
        SupplierHistory,
        TaskHistory,
    ]
