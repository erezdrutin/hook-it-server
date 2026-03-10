"""Drop all data from entity tables.

Usage:
    PYTHONPATH=. .venv/bin/python services/hook_core/scripts/seed/unseed.py [org_id]

If org_id is provided, deletes only that organization's data.
If omitted, deletes ALL data from all entity tables.
"""

from __future__ import annotations

import asyncio
import os
import sys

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

from sqlalchemy import delete  # noqa: E402

from common.async_sqlalchemy_client import DatabaseClient  # noqa: E402
from services.hook_core.entities.organizations.models import Organization  # noqa: E402
from services.hook_core.scripts.seed.layers import get_history_models, get_rollback_layers  # noqa: E402
from services.hook_core.settings import settings  # noqa: E402


async def unseed(org_id: str | None = None) -> None:
    db = DatabaseClient(database_url=settings.session_pooled_db_url)

    if org_id:
        print(f"Deleting data for organization: {org_id}")
    else:
        print("Deleting ALL data from entity tables")

    layers = get_rollback_layers()
    history_models = get_history_models()
    total_deleted = 0

    async with db.session_factory() as session:
        # Delete history tables first
        history_count = 0
        for model in history_models:
            stmt = delete(model).where(model.organization_id == org_id) if org_id else delete(model)
            result = await session.execute(stmt)
            count = result.rowcount or 0
            history_count += count
            if count > 0:
                print(f"  {model.__tablename__}: {count}")
        total_deleted += history_count
        print(f"  History tables: {history_count} records")

        for layer_idx, layer in enumerate(layers, start=1):
            layer_count = 0
            for model in layer:
                stmt = delete(model).where(model.organization_id == org_id) if org_id else delete(model)
                result = await session.execute(stmt)
                count = result.rowcount or 0
                layer_count += count
                if count > 0:
                    print(f"  {model.__tablename__}: {count}")

            total_deleted += layer_count
            print(f"  Layer {layer_idx}: {layer_count} records")

        # Delete organization if specific org_id provided
        if org_id:
            stmt = delete(Organization).where(Organization.id == org_id)
            result = await session.execute(stmt)
            org_count = result.rowcount or 0
            if org_count > 0:
                total_deleted += org_count
                print(f"  Organization: {org_count}")

        await session.commit()

    print(f"\nDone — {total_deleted} records deleted.")


if __name__ == "__main__":
    org_id_arg = sys.argv[1] if len(sys.argv) > 1 else None
    asyncio.run(unseed(org_id_arg))
