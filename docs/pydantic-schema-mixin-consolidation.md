# Pydantic Schema Mixin Consolidation Plan

## Problem

Every entity has 4-5 hand-written Pydantic schemas (Create, Update, Response, HistoryResponse, BulkUpdateItem) that duplicate the same fields from the SQLAlchemy model. Adding a column requires changes in 5 places. Fields like `modified_at` are inconsistently included.

## Solution

Replace duplicated schemas with a **single entity schema** composed with **shared Pydantic mixins** that mirror the existing SQLAlchemy mixins. SQLAlchemy side stays untouched.

## Mixin Hierarchy

```
BaseModel
├── ModifiedAtSchemaMixin          (modified_at)
│   └── ModifiedSchemaMixin        (+ modified_by)
├── CreatedSchemaMixin             (created_by, created_at)
├── AuditSchemaMixin               (extends Created + Modified = all 4 fields)
├── OrganizationSchemaMixin        (organization_id)
├── IdSchemaMixin                  (id)
├── HistorySchemaMixin             (history_id, version, changed_at, change_type)
├── ResponseSchemaMixin            (Id + Org + Audit, from_attributes=True)
│   └── HistoryResponseSchemaMixin (+ History)
└── BaseUpdateModel                (forces all fields optional)
```

## New File: `common/core_entity/schema_mixins.py`

```python
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel


class ModifiedAtSchemaMixin(BaseModel):
    """Just modified_at — used in Create and Update schemas for deferred task scheduling."""
    modified_at: datetime | None = None


class ModifiedSchemaMixin(ModifiedAtSchemaMixin):
    """modified_by + modified_at — used in Response schemas."""
    modified_by: str | None = None


class CreatedSchemaMixin(BaseModel):
    """created_by + created_at — used in Response schemas."""
    created_by: str | None = None
    created_at: datetime | None = None


class AuditSchemaMixin(CreatedSchemaMixin, ModifiedSchemaMixin):
    """Full audit: created_by, created_at, modified_by, modified_at."""
    pass


class OrganizationSchemaMixin(BaseModel):
    organization_id: uuid.UUID


class IdSchemaMixin(BaseModel):
    id: uuid.UUID


class HistorySchemaMixin(BaseModel):
    history_id: int
    version: int
    changed_at: datetime
    change_type: str


class BaseUpdateModel(BaseModel):
    """Inherit to make ALL fields optional (default None).

    Uses __init_subclass__ to rewrite field definitions so that every
    field becomes Optional with a default of None.
    """

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        for name, field_info in cls.model_fields.items():
            if field_info.is_required():
                field_info.default = None
                field_info.annotation = field_info.annotation | None
        cls.model_rebuild(force=True)


class ResponseSchemaMixin(IdSchemaMixin, OrganizationSchemaMixin, AuditSchemaMixin):
    """id + organization_id + full audit. Compose with entity schema for responses."""
    model_config = {"from_attributes": True}


class HistoryResponseSchemaMixin(ResponseSchemaMixin, HistorySchemaMixin):
    """Response fields + history fields."""
    pass
```

## Per-Entity Pattern (Accounts Example)

### Before (current — duplicated fields across 4 schemas)

```python
class AccountCreate(BaseModel):
    source: AccountSource = AccountSource.MANUAL
    source_id: str | None = None
    status: AccountStatus = AccountStatus.ACTIVE
    full_name: str | None = None
    phone: str | None = None
    email: str | None = None
    tags: list[str] | None = None
    department: str | None = None
    image_url: str | None = None


class AccountUpdate(BaseModel):
    source: AccountSource | None = None
    source_id: str | None = None
    status: AccountStatus | None = None
    full_name: str | None = None
    phone: str | None = None
    email: str | None = None
    tags: list[str] | None = None
    department: str | None = None
    image_url: str | None = None
    modified_at: datetime | None = None


class AccountResponse(BaseModel):
    id: uuid.UUID
    source: AccountSource
    source_id: str | None = None
    status: AccountStatus
    full_name: str | None = None
    phone: str | None = None
    email: str | None = None
    tags: list[str] | None = None
    department: str | None = None
    image_url: str | None = None
    organization_id: uuid.UUID
    created_by: str
    created_at: datetime
    modified_by: str
    modified_at: datetime
    model_config = {"from_attributes": True}


class AccountHistoryResponse(AccountResponse):
    history_id: int
    version: int
    changed_at: datetime
    change_type: str
```

### After (single schema + mixin composition)

```python
from common.core_entity.schema_mixins import (
    BaseUpdateModel,
    HistoryResponseSchemaMixin,
    ModifiedAtSchemaMixin,
    ResponseSchemaMixin,
)


class AccountSchema(BaseModel):
    source: AccountSource = AccountSource.MANUAL
    source_id: str | None = None
    status: AccountStatus = AccountStatus.ACTIVE
    full_name: str | None = None
    phone: str | None = None
    email: str | None = None
    tags: list[str] | None = None
    department: str | None = None
    image_url: str | None = None


class AccountCreate(AccountSchema, ModifiedAtSchemaMixin):
    pass


class AccountUpdate(BaseUpdateModel, AccountSchema, ModifiedAtSchemaMixin):
    pass


class AccountResponse(AccountSchema, ResponseSchemaMixin):
    pass


class AccountHistoryResponse(AccountSchema, HistoryResponseSchemaMixin):
    pass
```

## BulkUpdateItem Pattern

Some entities have a `BulkUpdateItem`. Two patterns exist:

### Pattern A: Full update + id (e.g. Shipment, Integration)

Currently `ShipmentBulkUpdateItem(ShipmentUpdate)` with `id: uuid.UUID`. After:

```python
class ShipmentBulkUpdateItem(ShipmentUpdate):
    id: uuid.UUID
```

Still works — inherits all-optional fields from `ShipmentUpdate` via `BaseUpdateModel`.

### Pattern B: Subset of fields (e.g. Storage, Location, License)

These are intentionally different from Update and stay hand-written.

## Entities with FK Fields on SA Model

Entities like Asset, License, Shipment, Storage, Location have FK columns (`product_id`, `site_id`, etc.) defined on the SA model, not in `XxxColumns`. Include them in the entity schema:

```python
class AssetSchema(BaseModel):
    product_id: uuid.UUID
    supplier_id: uuid.UUID
    shipment_id: uuid.UUID
    source: AssetSource = AssetSource.Manual
    source_id: str | None = None
    # ... all entity-specific fields including FKs
```

## Impact on Existing Code

| Component | Change needed? |
|---|---|
| SQLAlchemy models | **None** |
| Alembic migrations | **None** |
| AbstractEntityHandler | **None** — uses `model_dump(exclude_none=True)` / `model_dump(exclude_unset=True)` |
| AbstractEntityRouter | **None** — references schemas by class attribute |
| Entity routers | **None** — class names unchanged |
| Entity handlers | **None** |
| Entity `models.py` | **Yes** — rewrite Pydantic section |
| Imports | **Minimal** — class names preserved |
| Tests | **Verify** — behavior should match |

## Rollout Order

1. Create `common/core_entity/schema_mixins.py`
2. Convert `accounts/models.py` (pilot)
3. Run tests to validate
4. Convert remaining entities:
   - Simple: `organizations`
   - Standard CRUD: `sites`, `suppliers`, `integrations`, `onboarding_templates`
   - With FKs: `assets`, `licenses`, `shipments`, `storages`, `locations`
   - Special: `tasks` (extra scheduling fields), `events` (no history/update)

## Special Cases

- **Events** — no Update or history. `EventCreate(EventSchema)` + `EventResponse(EventSchema, ResponseSchemaMixin)`.
- **Tasks** — extra fields (TaskType, TaskOperation, etc.). Same pattern: `TaskSchema` base + compose.
- **Organizations** — SA-only, no Pydantic CRUD. Skip unless needed.

## Deferred Scheduling Support

`ModifiedAtSchemaMixin` provides `modified_at: datetime | None = None` on both Create and Update models. `AbstractEntityHandler` uses this for deferred task scheduling:

- **Create** with future `modified_at`: entity created with `_pending_status`, task scheduled to set `_active_status`
- **Update** with future `modified_at`: task scheduled with the update payload
- **Delete** with future `modified_at` (query param): entity set to `_pending_status`, task scheduled to archive

Status values (`_pending_status`, `_active_status`, `_archived_status`) are standardized on `SoftDeleteMixin`. See `docs/status-enum-standardization.md` for outlier migration plan.

## Net Effect

- ~500+ lines of duplicated field definitions eliminated
- Single source of truth per entity
- Adding a new field = 1 change in `XxxSchema` + 1 in `XxxColumns`
- Zero changes to infrastructure (handlers, routers, alembic)
