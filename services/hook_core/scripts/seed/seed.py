"""Populate the database with realistic fake data for a given organization.

Usage:
    PYTHONPATH=. .venv/bin/python services/hook_core/scripts/seed/seed.py

Requires:
    pip install faker
"""

from __future__ import annotations

import asyncio
import os
import random
import uuid
from datetime import datetime, timedelta

from faker import Faker

# Environment stubs — must be set before importing settings
for _k, _v in {
    "APP_ENV": "dev",
    "ADMIN_USER": "seed",
    "ADMIN_PASSWORD": "seed",
    "PRIORITY_API_KEY": "x",
    "PRIORITY_PROJECT_ID": "x",
    "GOOGLE_BILLING_PROJECT_ID": "x",
    "NANGO_SECRET_KEY": "x",
    "NANGO_PUBLIC_KEY": "x",
}.items():
    os.environ.setdefault(_k, _v)

from common.async_sqlalchemy_client import DatabaseClient  # noqa: E402
from common.core_entity.enums import TaskOperation, TaskRecurrence, TaskType  # noqa: E402
from services.hook_core.entities.accounts.models import AccountCreate  # noqa: E402
from services.hook_core.entities.assets.models import AssetCreate, AssetStatus  # noqa: E402
from services.hook_core.entities.events.models import EntityType, EventCreate, EventStatus  # noqa: E402
from services.hook_core.entities.integrations.models import IntegrationCreate  # noqa: E402
from services.hook_core.entities.licenses.models import LicenseCreate  # noqa: E402
from services.hook_core.entities.locations.models import LocationCreate  # noqa: E402
from services.hook_core.entities.onboarding_templates.models import Template, TemplateCreate, TemplateType  # noqa: E402
from services.hook_core.entities.organizations.models import Organization  # noqa: E402
from services.hook_core.entities.products.models import ProductCreate  # noqa: E402
from services.hook_core.entities.shipments.models import ShipmentCreate  # noqa: E402
from services.hook_core.entities.sites.models import SiteCreate  # noqa: E402
from services.hook_core.entities.storages.models import StorageCreate  # noqa: E402
from services.hook_core.entities.suppliers.models import SupplierCreate  # noqa: E402
from services.hook_core.entities.tasks.models import TaskCreate  # noqa: E402
from services.hook_core.scripts.seed.const import (  # noqa: E402
    ASSET_COUNT,
    CREATED_BY,
    DEPARTMENTS,
    EVENT_NAMES,
    INTEGRATION_PROVIDERS,
    LOCATION_NAMES,
    LOCATION_NOTES,
    ORGANIZATION_NAME,
    ORGANIZATION_SLUG,
    PRODUCT_CATALOG,
    PRODUCT_DESCRIPTIONS,
    RATIOS,
    SHIPMENT_NOTES,
    SITE_NOTES,
    STORAGE_NAMES,
    STORAGE_NOTES,
    SUPPLIER_NAMES,
    SUPPLIER_NOTES,
    scaled,
)
from services.hook_core.scripts.seed.history import apply_history_updates  # noqa: E402
from services.hook_core.scripts.seed.layers import get_rollout_layers  # noqa: E402
from services.hook_core.settings import settings  # noqa: E402

fake = Faker()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _pick_unique(pool: list[str], n: int) -> list[str]:
    chosen = random.sample(pool, min(n, len(pool)))
    while len(chosen) < n:
        chosen.append(f"{fake.word().title()} {random.randint(1, 99)}")
    return chosen[:n]


def _img(slug: str) -> str:
    return f"https://picsum.photos/seed/{slug}/200/200"


def _avatar() -> str:
    return f"https://i.pravatar.cc/150?u={uuid.uuid4().hex[:12]}"


def _maybe(pool: list[str]) -> str | None:
    return random.choice(pool) if random.random() > 0.4 else None


# ---------------------------------------------------------------------------
# Generators — return typed Pydantic Create models
# ---------------------------------------------------------------------------


def gen_sites(n: int) -> list[SiteCreate]:
    return [
        SiteCreate(
            name="HQ" if i == 0 else f"{fake.city()} Office",
            address=fake.street_address(),
            country=fake.country_code(),
            city=fake.city(),
            image_url=_img(f"site-{i}"),
            notes=_maybe(SITE_NOTES),
        )
        for i in range(n)
    ]


def gen_suppliers(n: int) -> list[SupplierCreate]:
    names = _pick_unique(SUPPLIER_NAMES, n)
    return [
        SupplierCreate(name=nm, country=fake.country_code(), notes=_maybe(SUPPLIER_NOTES), image_url=_img(f"sup-{nm}"))
        for nm in names
    ]


def gen_products(n: int) -> list[ProductCreate]:
    catalog = random.sample(PRODUCT_CATALOG, min(n, len(PRODUCT_CATALOG)))
    while len(catalog) < n:
        catalog.append((fake.catch_phrase(), fake.company(), fake.bothify("??-###")))
    return [
        ProductCreate(name=nm, brand=br, sku=sk, description=random.choice(PRODUCT_DESCRIPTIONS), image_url=_img(nm))
        for nm, br, sk in catalog[:n]
    ]


def gen_accounts(n: int) -> list[AccountCreate]:
    return [
        AccountCreate(
            full_name=fake.name(),
            email=fake.unique.email(),
            phone=fake.phone_number()[:20],
            department=random.choice(DEPARTMENTS),
            image_url=_avatar(),
        )
        for _ in range(n)
    ]


def gen_locations(n: int, site_ids: list[str]) -> list[LocationCreate]:
    names = _pick_unique(LOCATION_NAMES, n)
    return [
        LocationCreate(
            site_id=uuid.UUID(random.choice(site_ids)),
            name=nm,
            address=fake.street_address() if random.random() > 0.5 else None,
            image_url=_img(f"loc-{nm}"),
            notes=_maybe(LOCATION_NOTES),
        )
        for nm in names
    ]


def gen_storages(n: int, site_ids: list[str]) -> list[StorageCreate]:
    names = _pick_unique(STORAGE_NAMES, n)
    return [
        StorageCreate(
            site_id=uuid.UUID(random.choice(site_ids)),
            name=nm,
            image_url=_img(f"stor-{nm}"),
            notes=_maybe(STORAGE_NOTES),
        )
        for nm in names
    ]


def gen_shipments(n: int, site_ids: list[str], supplier_ids: list[str], account_ids: list[str]) -> list[ShipmentCreate]:
    base = datetime.now() - timedelta(days=180)
    return [
        ShipmentCreate(
            date=base + timedelta(days=random.randint(0, 180)),
            site_id=uuid.UUID(random.choice(site_ids)),
            supplier_id=uuid.UUID(random.choice(supplier_ids)),
            receiver_id=uuid.UUID(random.choice(account_ids)) if account_ids and random.random() > 0.3 else None,
            notes=_maybe(SHIPMENT_NOTES),
            tags=random.sample(["urgent", "fragile", "international", "return"], k=random.randint(0, 2)) or None,
        )
        for _ in range(n)
    ]


def gen_licenses(n: int, product_ids: list[str], account_ids: list[str]) -> list[LicenseCreate]:
    return [
        LicenseCreate(
            product_id=uuid.UUID(random.choice(product_ids)),
            account_id=uuid.UUID(random.choice(account_ids)) if account_ids and random.random() > 0.3 else None,
            renewal_date=fake.date_time_between(start_date="now", end_date="+365d") if random.random() > 0.4 else None,
            tags=random.sample(["annual", "perpetual", "trial", "enterprise"], k=random.randint(0, 2)) or None,
        )
        for _ in range(n)
    ]


def gen_integrations(n: int) -> list[IntegrationCreate]:
    providers = _pick_unique(INTEGRATION_PROVIDERS, n)
    return [
        IntegrationCreate(provider_id=p, connection_id=str(uuid.uuid4()) if random.random() > 0.3 else None)
        for p in providers
    ]


def gen_templates(n: int) -> list[TemplateCreate]:
    items = []
    for i in range(n):
        tt = TemplateType.onboarding if i % 2 == 0 else TemplateType.offboarding
        items.append(
            TemplateCreate(
                name=f"{'Onboarding' if tt == TemplateType.onboarding else 'Offboarding'} Template v{i + 1}",
                description=fake.sentence(),
                template_type=tt,
                items=[{"step": j + 1, "title": fake.bs().title(), "done": False} for j in range(random.randint(3, 8))],
            )
        )
    return items


def gen_tasks(n: int, entity_ids: dict[str, list[str]]) -> list[TaskCreate]:
    task_types = [TaskType.ASSET, TaskType.ACCOUNT, TaskType.PRODUCT]
    operations = [TaskOperation.CREATE, TaskOperation.UPDATE, TaskOperation.DELETE]
    schedules = ["0 * * * *", "0 0 * * *", "30 14 * * *", f"{random.randint(0, 59)} {random.randint(0, 23)} * * *"]
    items = []
    for _ in range(n):
        task_type = random.choice(task_types)
        pool = entity_ids.get(task_type.value, [])
        items.append(
            TaskCreate(
                task_type=task_type,
                operation=random.choice(operations),
                recurrence=random.choice([TaskRecurrence.ONE_TIME, TaskRecurrence.RECURRING]),
                payload={"entity_id": random.choice(pool) if pool else str(uuid.uuid4())},
                schedule=random.choice(schedules),
            )
        )
    return items


def gen_events(n: int, entity_ids: dict[str, list[str]]) -> list[EventCreate]:
    etypes = [EntityType.PRODUCT, EntityType.ASSET, EntityType.USER, EntityType.SUPPLIER, EntityType.SITE]
    statuses = [EventStatus.SUCCESS, EventStatus.ERROR, EventStatus.PENDING]
    items = []
    for _ in range(n):
        et = random.choice(etypes)
        pool = entity_ids.get(et.value, [])
        items.append(
            EventCreate(
                name=random.choice(EVENT_NAMES),
                entity_type=et,
                entity_ids=[random.choice(pool)] if pool else [],
                description=fake.sentence() if random.random() > 0.5 else None,
                status=random.choice(statuses),
            )
        )
    return items


def gen_assets(
    n: int,
    product_ids: list[str],
    supplier_ids: list[str],
    shipment_ids: list[str],
    site_ids: list[str],
    location_ids: list[str],
    storage_ids: list[str],
    account_ids: list[str],
) -> list[AssetCreate]:
    statuses = [
        AssetStatus.Storage,
        AssetStatus.Office,
        AssetStatus.Custody,
        AssetStatus.Pending,
        AssetStatus.Maintenance,
    ]
    items = []
    for _ in range(n):
        st = random.choice(statuses)
        asset = AssetCreate(
            product_id=uuid.UUID(random.choice(product_ids)),
            supplier_id=uuid.UUID(random.choice(supplier_ids)),
            shipment_id=uuid.UUID(random.choice(shipment_ids)),
            serial=fake.bothify("SN-??????-####").upper(),
            cost=round(random.uniform(50, 3500), 2),
            tags=random.sample(["laptop", "phone", "peripheral", "monitor", "accessory"], k=random.randint(1, 2)),
            status=st,
            image_url=_img(f"asset-{uuid.uuid4().hex[:8]}"),
        )
        if st == AssetStatus.Custody and account_ids:
            asset.account_id = uuid.UUID(random.choice(account_ids))
            asset.checkout_date = fake.date_time_between(start_date="-90d")
        elif st == AssetStatus.Office and site_ids and location_ids:
            asset.site_id = uuid.UUID(random.choice(site_ids))
            asset.location_id = uuid.UUID(random.choice(location_ids))
        elif st == AssetStatus.Storage and site_ids and storage_ids:
            asset.site_id = uuid.UUID(random.choice(site_ids))
            asset.storage_id = uuid.UUID(random.choice(storage_ids))
        items.append(asset)
    return items


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


async def _create_many[T](db: DatabaseClient, orm_model, payloads: list[T], org_id: str) -> list[str]:
    ids: list[str] = []
    for payload in payloads:
        try:
            record = await db.create(orm_model, payload.model_dump(exclude_none=True), org_id, CREATED_BY)
            ids.append(str(record.id))
        except Exception as e:
            print(f"    WARN {orm_model.__tablename__}: {str(e)[:200]}")
    return ids


async def seed() -> None:
    from services.hook_core.entities.accounts.models import Account
    from services.hook_core.entities.assets.models import Asset
    from services.hook_core.entities.events.models import Event
    from services.hook_core.entities.integrations.models import Integration
    from services.hook_core.entities.licenses.models import License
    from services.hook_core.entities.locations.models import Location
    from services.hook_core.entities.products.models import Product
    from services.hook_core.entities.shipments.models import Shipment
    from services.hook_core.entities.sites.models import Site
    from services.hook_core.entities.storages.models import Storage
    from services.hook_core.entities.suppliers.models import Supplier
    from services.hook_core.entities.tasks.models import Task

    db = DatabaseClient(database_url=settings.session_pooled_db_url)

    # --- Create organization ---
    org_id_val = uuid.uuid4()
    org_id = str(org_id_val)
    async with db.session_factory() as session:
        org = Organization(
            id=org_id_val,
            name=ORGANIZATION_NAME,
            slug=f"{ORGANIZATION_SLUG}-{uuid.uuid4().hex[:6]}",
            status="Active",
            created_by=CREATED_BY,
            modified_by=CREATED_BY,
        )
        session.add(org)
        await session.commit()
    print(f"Organization: {org_id}")

    counts = {k: scaled(k) for k in RATIOS}
    print(f"\nSeeding ({ASSET_COUNT} assets, scale {ASSET_COUNT / 100:.1f}x):")
    for e, n in {**counts, "assets": ASSET_COUNT}.items():
        print(f"  {e:>15s}: {n}")
    print()

    # Generator mapping
    generators = {
        Site: lambda: gen_sites(counts["sites"]),
        Supplier: lambda: gen_suppliers(counts["suppliers"]),
        Product: lambda: gen_products(counts["products"]),
        Account: lambda: gen_accounts(counts["accounts"]),
        Integration: lambda: gen_integrations(counts["integrations"]),
        Template: lambda: gen_templates(counts["templates"]),
        Location: lambda: gen_locations(counts["locations"], id_map[Site]),
        Storage: lambda: gen_storages(counts["storages"], id_map[Site]),
        Shipment: lambda: gen_shipments(counts["shipments"], id_map[Site], id_map[Supplier], id_map[Account]),
        License: lambda: gen_licenses(counts["licenses"], id_map[Product], id_map[Account]),
        Asset: lambda: gen_assets(
            ASSET_COUNT,
            id_map[Product],
            id_map[Supplier],
            id_map[Shipment],
            id_map[Site],
            id_map[Location],
            id_map[Storage],
            id_map[Account],
        ),
        Event: lambda: gen_events(
            counts["events"],
            {
                "product": id_map[Product],
                "asset": id_map[Asset],
                "user": id_map[Account],
                "supplier": id_map[Supplier],
                "site": id_map[Site],
            },
        ),
        Task: lambda: gen_tasks(
            counts["tasks"], {"asset": id_map[Asset], "account": id_map[Account], "product": id_map[Product]}
        ),
    }

    id_map: dict[type, list[str]] = {}
    layers = get_rollout_layers()

    # Models without history tables
    no_history = {Event}

    for layer_idx, layer in enumerate(layers, start=1):
        layer_counts = []
        for model in layer:
            if model not in generators:
                continue
            payloads = generators[model]()
            ids = await _create_many(db, model, payloads, org_id)
            id_map[model] = ids
            layer_counts.append(f"{len(ids)} {model.__tablename__}")
        print(f"  Layer {layer_idx}: {', '.join(layer_counts)}")

    # --- Generate history versions via selective updates ---
    print("\n  Generating history versions...")
    total_updates = 0
    for model, ids in id_map.items():
        if model in no_history or model not in generators:
            continue
        updates = await apply_history_updates(db, model, ids, generators[model], org_id)
        if updates:
            total_updates += updates
    print(f"  History: {total_updates} updates applied")

    total = sum(len(ids) for ids in id_map.values()) + 1
    print(f"\nDone — {total} records in organization '{org_id}'.")


if __name__ == "__main__":
    asyncio.run(seed())
