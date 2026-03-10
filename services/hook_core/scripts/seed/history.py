"""Generate history versions by selectively updating seeded records.

Distribution: 50% keep 1 version, 35% get 2 versions, 15% get 3 versions.
Each update generates a fresh payload from the same generator used during creation,
then picks a random subset of its fields to simulate a realistic partial edit.
"""

from __future__ import annotations

import random
import uuid
from collections.abc import Callable

from pydantic import BaseModel

from common.async_sqlalchemy_client import DatabaseClient
from services.hook_core.scripts.seed.const import CREATED_BY

# Keys that should never appear in an update (they are set-once or DB-managed)
_EXCLUDE_KEYS = frozenset({"id", "organization_id", "created_by", "created_at"})


def _random_partial(payload: BaseModel) -> dict:
    """Dump a generated payload and return a random subset of its fields."""
    full = payload.model_dump(exclude_none=True)
    keys = [k for k in full if k not in _EXCLUDE_KEYS]
    if not keys:
        return full
    n = random.randint(1, max(1, len(keys) // 2))
    chosen = random.sample(keys, n)
    return {k: full[k] for k in chosen}


async def apply_history_updates(
    db: DatabaseClient, orm_model: type, ids: list[str], generator: Callable[[], list[BaseModel]], org_id: str
) -> int:
    """Update a subset of *ids* to create history versions.

    For each record selected for update, a brand-new payload is generated via
    *generator*, a random subset of its attributes is extracted, and those are
    written as a partial update — exactly how a real user edit would look.
    """
    if not ids:
        return 0

    shuffled = ids[:]
    random.shuffle(shuffled)
    n = len(shuffled)

    cut1 = int(n * 0.50)
    cut2 = int(n * 0.85)
    one_update = shuffled[cut1:cut2]
    two_updates = shuffled[cut2:]

    update_count = 0

    for record_id in one_update:
        try:
            payload = generator()[0]
            data = _random_partial(payload)
            await db.update(orm_model, uuid.UUID(record_id), data, org_id, CREATED_BY)
            update_count += 1
        except Exception:
            pass

    for record_id in two_updates:
        try:
            p1, p2 = generator()[0], generator()[0]
            d1, d2 = _random_partial(p1), _random_partial(p2)
            await db.update(orm_model, uuid.UUID(record_id), d1, org_id, CREATED_BY)
            await db.update(orm_model, uuid.UUID(record_id), d2, org_id, CREATED_BY)
            update_count += 2
        except Exception:
            pass

    return update_count
