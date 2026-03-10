# Entity Schema Mixin Alignment Plan

## Goal

Align all entity `models.py` files with the **accounts pattern** — a single `XxxSchema` base class composed with `common/core_entity/schema_mixins.py` mixins. Accounts is already done; this doc covers every remaining entity.

## Reference: Accounts Pattern

```python
# 1. Single schema with all entity-specific fields
class AccountSchema(BaseModel):
    source: AccountSource = AccountSource.Manual
    source_id: str | None = None
    status: AccountStatus = AccountStatus.Active
    full_name: str | None = None
    # ...

# 2. Create = Schema + ModifiedAtSchemaMixin
class AccountCreate(AccountSchema, ModifiedAtSchemaMixin):
    pass

# 3. Update = IdSchemaMixin + BaseUpdateModel + Schema + ModifiedAtSchemaMixin
class AccountUpdate(IdSchemaMixin, BaseUpdateModel, AccountSchema, ModifiedAtSchemaMixin):
    pass

# 4. Response = Schema + ResponseSchemaMixin (provides id, org_id, audit fields, from_attributes)
class AccountResponse(AccountSchema, ResponseSchemaMixin):
    pass

# 5. HistoryResponse = Schema + HistoryResponseSchemaMixin
class AccountHistoryResponse(AccountSchema, HistoryResponseSchemaMixin):
    pass
```

**Key imports from `common/core_entity/schema_mixins`:**
- `BaseUpdateModel` — metaclass makes all inherited fields Optional with `None` default
- `ModifiedAtSchemaMixin` — adds `modified_at: datetime | None = None` (deferred scheduling)
- `IdSchemaMixin` — adds `id: uuid.UUID`
- `ResponseSchemaMixin` — adds `id`, `organization_id`, audit fields + `from_attributes=True`
- `HistoryResponseSchemaMixin` — ResponseSchemaMixin + `history_id`, `version`, `changed_at`, `change_type`

**What gets removed from each entity:**
- Manually repeated `model_config = {"from_attributes": True}` on Create/Update/Response
- Manually declared `id`, `organization_id`, `created_by`, `created_at`, `modified_by`, `modified_at` on Response
- Manually declared `history_id`, `version`, `changed_at`, `change_type` on HistoryResponse
- Manually declared `modified_at: datetime | None = None` on Update
- All per-field duplication between Create, Update, Response

---

## Entity-by-Entity Changes

### 1. Assets (`entities/assets/models.py`)

**Current state:** All schemas are standalone `BaseModel` subclasses with fully duplicated fields. `AssetCreate` and `AssetUpdate` include FK fields (`product_id`, `supplier_id`, `shipment_id`, `site_id`, `location_id`, `storage_id`, `account_id`). `AssetResponse` manually declares `id`, `organization_id`, and all 4 audit fields. `model_config` is set on Create, Update, and Response individually.

**Changes:**

1. Add `AssetSchema(BaseModel)` containing all entity fields **including FK fields** (`product_id`, `supplier_id`, `shipment_id`, `site_id`, `location_id`, `storage_id`, `account_id`, `source`, `source_id`, `serial`, `cost`, `tags`, `status`, `checkin_date`, `checkout_date`, `image_url`, `warranties`).
2. Replace `AssetCreate` → `AssetCreate(AssetSchema, ModifiedAtSchemaMixin): pass`
3. Replace `AssetUpdate` → `AssetUpdate(IdSchemaMixin, BaseUpdateModel, AssetSchema, ModifiedAtSchemaMixin): pass`
4. Replace `AssetResponse` → `AssetResponse(AssetSchema, ResponseSchemaMixin): pass`
5. Replace `AssetHistoryResponse(AssetResponse)` → `AssetHistoryResponse(AssetSchema, HistoryResponseSchemaMixin): pass`
6. `AssetBulkCreateRequest` / `AssetBulkDeleteRequest` — **keep as-is** (simple wrappers).
7. Add imports: `BaseUpdateModel`, `HistoryResponseSchemaMixin`, `IdSchemaMixin`, `ModifiedAtSchemaMixin`, `ResponseSchemaMixin` from `common.core_entity.schema_mixins`.
8. Remove `from datetime import datetime` import (no longer needed for manual field declarations).
9. Remove `model_config` from individual schemas (provided by `ResponseSchemaMixin`).

**FK handling note:** `product_id`, `supplier_id`, `shipment_id` are required UUIDs in Create but optional (None default) in Update. This works because `BaseUpdateModel`'s metaclass makes all fields optional. `site_id`, `location_id`, `storage_id`, `account_id` are already `Optional[uuid.UUID]` in the schema.

---

### 2. Products (`entities/products/models.py`)

**Current state:** Standalone schemas with duplicated fields. No FK fields. `ProductCreate` has no `model_config`. `ProductUpdate` has no `model_config`.

**Changes:**

1. Add `ProductSchema(BaseModel)` with: `source`, `source_id`, `name`, `sku`, `description`, `status`, `brand`, `tags`, `image_url`.
2. Replace `ProductCreate` → `ProductCreate(ProductSchema, ModifiedAtSchemaMixin): pass`
3. Replace `ProductUpdate` → `ProductUpdate(IdSchemaMixin, BaseUpdateModel, ProductSchema, ModifiedAtSchemaMixin): pass`
4. Replace `ProductResponse` → `ProductResponse(ProductSchema, ResponseSchemaMixin): pass`
5. Replace `ProductHistoryResponse` → `ProductHistoryResponse(ProductSchema, HistoryResponseSchemaMixin): pass`
6. `BulkCreateProductsRequest` / `BulkDeleteProductsRequest` — **keep as-is**.
7. Add schema_mixins imports, remove manual `datetime` field declarations.

---

### 3. Sites (`entities/sites/models.py`)

**Current state:** Standalone schemas with `model_config` on Create, Update, and Response. No FK fields.

**Changes:**

1. Add `SiteSchema(BaseModel)` with: `name`, `address`, `country`, `city`, `status`, `tags`, `work_hours`, `image_url`, `notes`.
2. Replace `SiteCreate` → `SiteCreate(SiteSchema, ModifiedAtSchemaMixin): pass`
3. Replace `SiteUpdate` → `SiteUpdate(IdSchemaMixin, BaseUpdateModel, SiteSchema, ModifiedAtSchemaMixin): pass`
4. Replace `SiteResponse` → `SiteResponse(SiteSchema, ResponseSchemaMixin): pass`
5. Replace `SiteHistoryResponse` → `SiteHistoryResponse(SiteSchema, HistoryResponseSchemaMixin): pass`
6. `BulkSiteCreate`, `BulkSiteUpdate`, `BulkSiteDelete` — **keep as-is**.
7. `SiteUpdateItem(SiteUpdate)` — **keep as-is**, it inherits from the new `SiteUpdate` which uses `BaseUpdateModel`.
8. Remove individual `model_config` from Create, Update.

---

### 4. Suppliers (`entities/suppliers/models.py`)

**Current state:** Standalone schemas. No FK fields. `SupplierResponse` declares audit fields in unusual order (`modified_by`, `modified_at`, `created_by`, `created_at`, `organization_id`).

**Changes:**

1. Add `SupplierSchema(BaseModel)` with: `name`, `address`, `country`, `notes`, `status`, `tags`, `work_hours`, `image_url`, `contacts`.
2. Replace `SupplierCreate` → `SupplierCreate(SupplierSchema, ModifiedAtSchemaMixin): pass`
3. Replace `SupplierUpdate` → `SupplierUpdate(IdSchemaMixin, BaseUpdateModel, SupplierSchema, ModifiedAtSchemaMixin): pass`
4. Replace `SupplierResponse` → `SupplierResponse(SupplierSchema, ResponseSchemaMixin): pass`
5. Replace `SupplierHistoryResponse` → `SupplierHistoryResponse(SupplierSchema, HistoryResponseSchemaMixin): pass`
6. `SupplierBulkUpdateItem` — **keep as-is** (hand-written subset, not extending SupplierUpdate). However, consider aligning: if it should match all Update fields, change to `SupplierBulkUpdateItem(SupplierUpdate): id: uuid.UUID`. If intentionally missing `modified_at`, keep hand-written.
7. `BulkDeleteRequest` — **keep as-is** (but rename to `SupplierBulkDeleteRequest` for consistency).

---

### 5. Locations (`entities/locations/models.py`)

**Current state:** Standalone schemas. Has FK `site_id` (required). `LocationResponse` declares audit fields.

**Changes:**

1. Add `LocationSchema(BaseModel)` with: `site_id: uuid.UUID`, `name`, `address`, `status`, `tags`, `image_url`, `notes`.

   **Note:** `site_id` is required on Create but should be optional on Update. Since `BaseUpdateModel` makes all fields optional, including `site_id` in the schema works correctly — it's required on Create (through `LocationSchema`) and optional on Update (through `BaseUpdateModel`).

2. Replace `LocationCreate` → `LocationCreate(LocationSchema, ModifiedAtSchemaMixin): pass`
3. Replace `LocationUpdate` → `LocationUpdate(IdSchemaMixin, BaseUpdateModel, LocationSchema, ModifiedAtSchemaMixin): pass`
4. Replace `LocationResponse` → `LocationResponse(LocationSchema, ResponseSchemaMixin): pass`
5. Replace `LocationHistoryResponse` → `LocationHistoryResponse(LocationSchema, HistoryResponseSchemaMixin): pass`
6. `LocationBulkUpdateItem` — **keep as-is** (hand-written subset without `modified_at`).

---

### 6. Storages (`entities/storages/models.py`)

**Current state:** Standalone schemas. Has FK `site_id` (required). `StorageResponse` places `model_config` at end. Audit fields in unusual order.

**Changes:**

1. Add `StorageSchema(BaseModel)` with: `site_id: uuid.UUID`, `name`, `address`, `status`, `tags`, `image_url`, `notes`.
2. Replace `StorageCreate` → `StorageCreate(StorageSchema, ModifiedAtSchemaMixin): pass`
3. Replace `StorageUpdate` → `StorageUpdate(IdSchemaMixin, BaseUpdateModel, StorageSchema, ModifiedAtSchemaMixin): pass`
4. Replace `StorageResponse` → `StorageResponse(StorageSchema, ResponseSchemaMixin): pass`
5. Replace `StorageHistoryResponse` → `StorageHistoryResponse(StorageSchema, HistoryResponseSchemaMixin): pass`
6. `StorageBulkUpdateItem` — **keep as-is** (hand-written subset).

---

### 7. Shipments (`entities/shipments/models.py`)

**Current state:** Standalone schemas. Has FK fields: `site_id`, `supplier_id` (required), `receiver_id` (optional). Uses `ConfigDict` instead of dict for `model_config`. Imports `FieldMeta`, `FieldType` from changelog (SA model only).

**Changes:**

1. Add `ShipmentSchema(BaseModel)` with: `date: datetime`, `site_id: uuid.UUID`, `supplier_id: uuid.UUID`, `receiver_id: uuid.UUID | None = None`, `image_url`, `notes`, `tags`, `shipment_number: str | None = None`, `status: ShipmentStatus` (note: `status` has a default in the SA model but not in the current Create schema — set default to `ShipmentStatus.Active` in schema).

   **Note:** `shipment_number` is `str | None = None` in Create (server generates default) but required `str` in Response. Since the schema is the base for both, it should be `str | None = None` — the DB always fills it, and `from_attributes` will serialize the actual value.

2. Replace `ShipmentCreate` → `ShipmentCreate(ShipmentSchema, ModifiedAtSchemaMixin): pass`
3. Replace `ShipmentUpdate` → `ShipmentUpdate(IdSchemaMixin, BaseUpdateModel, ShipmentSchema, ModifiedAtSchemaMixin): pass`
4. Replace `ShipmentResponse` → `ShipmentResponse(ShipmentSchema, ResponseSchemaMixin): pass`
5. Replace `ShipmentHistoryResponse` → `ShipmentHistoryResponse(ShipmentSchema, HistoryResponseSchemaMixin): pass`
6. `ShipmentBulkUpdateItem(ShipmentUpdate)` — **keep as-is** (extends Update, adds `id`). Wait — currently it already extends ShipmentUpdate. After refactor, ShipmentUpdate will use BaseUpdateModel, so `ShipmentBulkUpdateItem(ShipmentUpdate): id: uuid.UUID` might conflict with Update already having `id` from `IdSchemaMixin`. **Solution:** Since `AccountUpdate` already includes `IdSchemaMixin`, and `ShipmentBulkUpdateItem` is the same as `ShipmentUpdate` (which already has `id`), `ShipmentBulkUpdateItem` can be **removed** — `ShipmentUpdate` already carries `id`. If the semantics differ (BulkUpdateItem requires `id` while Update has it optional), keep `ShipmentBulkUpdateItem` as `ShipmentBulkUpdateItem(ShipmentUpdate): pass` with an `id` override that is required. **Actually**: looking at accounts, `AccountUpdate` includes `IdSchemaMixin` which provides `id: uuid.UUID` as required. So `ShipmentBulkUpdateItem` becomes redundant since `ShipmentUpdate` already has a required `id`. **Remove `ShipmentBulkUpdateItem`** and use `ShipmentUpdate` directly.
7. Remove `ConfigDict` import (replaced by mixin).

---

### 8. Licenses (`entities/licenses/models.py`)

**Current state:** Standalone schemas. Has FK fields: `product_id` (required), `account_id` (optional). `model_config` placed at end of `LicenseResponse`.

**Changes:**

1. Add `LicenseSchema(BaseModel)` with: `product_id: uuid.UUID`, `account_id: uuid.UUID | None = None`, `source`, `status`, `renewal_date`, `tags`.
2. Replace `LicenseCreate` → `LicenseCreate(LicenseSchema, ModifiedAtSchemaMixin): pass`
3. Replace `LicenseUpdate` → `LicenseUpdate(IdSchemaMixin, BaseUpdateModel, LicenseSchema, ModifiedAtSchemaMixin): pass`
4. Replace `LicenseResponse` → `LicenseResponse(LicenseSchema, ResponseSchemaMixin): pass`
5. Replace `LicenseHistoryResponse` → `LicenseHistoryResponse(LicenseSchema, HistoryResponseSchemaMixin): pass`
6. `LicenseBulkUpdateItem` — same situation as Shipments. Since `LicenseUpdate` now has `id` from `IdSchemaMixin`, `LicenseBulkUpdateItem` becomes redundant. **Remove it** and use `LicenseUpdate` directly. **Or** if the bulk item intentionally excludes `modified_at`, keep it hand-written.

   **Decision:** Check if `LicenseBulkUpdateItem` currently excludes `modified_at`. Current code: yes, it does NOT include `modified_at`. If this is intentional, keep it as a hand-written class. If not, remove and use `LicenseUpdate`.

---

### 9. Integrations (`entities/integrations/models.py`)

**Current state:** Standalone schemas. No FK fields. Uses `ConfigDict` for `model_config`. Has `IntegrationBulkUpdateItem(IntegrationUpdate)`.

**Changes:**

1. Add `IntegrationSchema(BaseModel)` with: `provider_id: str`, `connection_id: str | None = None`, `status: IntegrationStatus = IntegrationStatus.Active`, `integration_metadata: dict | None = None`.
2. Replace `IntegrationCreate` → `IntegrationCreate(IntegrationSchema, ModifiedAtSchemaMixin): pass`
3. Replace `IntegrationUpdate` → `IntegrationUpdate(IdSchemaMixin, BaseUpdateModel, IntegrationSchema, ModifiedAtSchemaMixin): pass`
4. Replace `IntegrationResponse` → `IntegrationResponse(IntegrationSchema, ResponseSchemaMixin): pass`
5. Replace `IntegrationHistoryResponse` → `IntegrationHistoryResponse(IntegrationSchema, HistoryResponseSchemaMixin): pass`
6. `IntegrationBulkUpdateItem(IntegrationUpdate)` — extends Update and adds `id`. Since Update now has `id` via `IdSchemaMixin`, this becomes redundant. **Remove it**.
7. Remove `ConfigDict` import.

---

### 10. Onboarding Templates (`entities/onboarding_templates/models.py`)

**Current state:** Standalone schemas with `model_config` on Create, Update, Response, BulkCreate, BulkDelete. No FK fields.

**Changes:**

1. Add `TemplateSchema(BaseModel)` with: `name: str`, `description: str | None = None`, `template_type: TemplateType = TemplateType.onboarding`, `tags: list[str] | None = None`, `items: list[dict] = []`, `status: TemplateStatus = TemplateStatus.Active`.

   **Note:** `status` is not in the current `TemplateCreate` but IS in `TemplateUpdate`. Including it in the schema with a default means Create will accept it too (which is fine — matches the DB default).

2. Replace `TemplateCreate` → `TemplateCreate(TemplateSchema, ModifiedAtSchemaMixin): pass`
3. Replace `TemplateUpdate` → `TemplateUpdate(IdSchemaMixin, BaseUpdateModel, TemplateSchema, ModifiedAtSchemaMixin): pass`
4. Replace `TemplateResponse` → `TemplateResponse(TemplateSchema, ResponseSchemaMixin): pass`
5. Replace `TemplateHistoryResponse` → `TemplateHistoryResponse(TemplateSchema, HistoryResponseSchemaMixin): pass`
6. `TemplateBulkCreateRequest` / `TemplateBulkDeleteRequest` — **keep as-is** but remove `model_config` (not needed on request wrappers).

---

### 11. Tasks (`entities/tasks/models.py`)

**Current state:** Standalone schemas. No FK fields. Enums imported from `services.hook_core.enums`. No `model_config` on Create/Update. `TaskUpdate` does NOT have `modified_at`.

**Changes:**

1. Add `TaskSchema(BaseModel)` with: `task_type: TaskType`, `operation: TaskOperation`, `recurrence: TaskRecurrence`, `payload: dict`, `schedule: str`, `status: TaskStatus = TaskStatus.PENDING`.
2. Replace `TaskCreate` → `TaskCreate(TaskSchema, ModifiedAtSchemaMixin): pass`
3. Replace `TaskUpdate` → `TaskUpdate(IdSchemaMixin, BaseUpdateModel, TaskSchema, ModifiedAtSchemaMixin): pass`

   **Note:** Adding `ModifiedAtSchemaMixin` to `TaskUpdate` is a new addition (wasn't there before). This aligns with the deferred scheduling pattern. If tasks should NOT support deferred updates, omit `ModifiedAtSchemaMixin` from `TaskUpdate`. **Recommendation:** Include it for consistency — the handler ignores `modified_at` if deferred scheduling isn't enabled for this entity.

4. Replace `TaskResponse` → `TaskResponse(TaskSchema, ResponseSchemaMixin): pass`
5. Replace `TaskHistoryResponse` → `TaskHistoryResponse(TaskSchema, HistoryResponseSchemaMixin): pass`
6. `TaskBulkCreateRequest` / `TaskBulkDeleteRequest` — **keep as-is**.

---

### 12. Events (`entities/events/models.py`) — SPECIAL CASE

**Current state:** Events are **immutable audit records**. They have:
- No `Update` schema (no updates allowed)
- No `History` / `HistoryResponse` (events ARE the history)
- No `SoftDeleteMixin` (records are permanent)
- Uses `CreateAuditMixin` instead of `AuditMixin` (only `created_by`/`created_at`, no `modified_by`/`modified_at`)
- Custom handler (`EventHandler`) that does NOT extend `AbstractEntityHandler`
- Custom router that does NOT extend `AbstractEntityRouter`

**Changes:**

1. Add `EventSchema(BaseModel)` with: `name: str`, `description: str | None = None`, `entity_type: EntityType`, `entity_ids: list[str] | None = None`, `status: EventStatus = EventStatus.Error`.
2. Replace `EventCreate` → `EventCreate(EventSchema): pass`

   **Note:** No `ModifiedAtSchemaMixin` — events don't support deferred scheduling or modifications.

3. Replace `EventResponse`:

   Events use `CreateAuditMixin` (only `created_by`/`created_at`), NOT full `AuditMixin`. They also have `id` and `organization_id`. `ResponseSchemaMixin` provides the full audit (including `modified_by`/`modified_at`) which is **wrong** for events.

   **Options:**
   - **Option A (recommended):** Create a `CreateResponseSchemaMixin` in `schema_mixins.py`:
     ```python
     class CreateResponseSchemaMixin(IdSchemaMixin, OrganizationSchemaMixin, CreatedSchemaMixin):
         model_config = {"from_attributes": True}
     ```
     Then: `EventResponse(EventSchema, CreateResponseSchemaMixin): pass`

   - **Option B:** Keep `EventResponse` hand-written (only 3 extra fields beyond schema).

   **Recommendation:** Option A — adds a small, reusable mixin that correctly models the create-only audit pattern. If other immutable entities are added in the future, they'll benefit too.

4. `BulkCreateEventsRequest` — **keep as-is**.
5. No `EventUpdate`, `EventHistoryResponse` — none needed.

**Handler/Router:** Events currently use a **custom handler and router** (not `AbstractEntityHandler`/`AbstractEntityRouter`). This is correct — events don't support update, delete, history, or changelog operations. **No handler/router changes needed.**

---

### 13. Organizations (`entities/organizations/models.py`) — SKIP

**Current state:** SA-only models (`Organization`, `OrganizationMembership`). No Pydantic CRUD schemas.

**No changes needed.** Organizations are managed through a different flow (not entity CRUD).

---

## New Mixin Needed: `CreateResponseSchemaMixin`

Add to `common/core_entity/schema_mixins.py`:

```python
class CreateResponseSchemaMixin(IdSchemaMixin, OrganizationSchemaMixin, CreatedSchemaMixin):
    """id + organization_id + created audit only. For immutable entities like Events."""
    model_config = {"from_attributes": True}
```

Place it between `HistorySchemaMixin` and `ResponseSchemaMixin` in the file.

---

## BulkUpdateItem Consolidation Summary

| Entity | Current BulkUpdateItem | After Alignment |
|---|---|---|
| Assets | `AssetBulkCreateRequest`, `AssetBulkDeleteRequest` (no BulkUpdateItem) | **Keep as-is** |
| Shipments | `ShipmentBulkUpdateItem(ShipmentUpdate)` + `id` | **Remove** — `ShipmentUpdate` now has `id` |
| Locations | `LocationBulkUpdateItem` (hand-written subset, no `modified_at`) | **Keep as-is** |
| Storages | `StorageBulkUpdateItem` (hand-written subset, no `modified_at`) | **Keep as-is** |
| Suppliers | `SupplierBulkUpdateItem` (hand-written subset, no `modified_at`) | **Keep as-is** |
| Licenses | `LicenseBulkUpdateItem` (hand-written subset, no `modified_at`) | **Keep as-is** |
| Integrations | `IntegrationBulkUpdateItem(IntegrationUpdate)` + `id` | **Remove** — `IntegrationUpdate` now has `id` |
| Templates | `TemplateBulkCreateRequest`, `TemplateBulkDeleteRequest` (no BulkUpdateItem) | **Keep as-is** |
| Tasks | `TaskBulkCreateRequest`, `TaskBulkDeleteRequest` (no BulkUpdateItem) | **Keep as-is** |

---

## `model_config` Cleanup

`ResponseSchemaMixin` provides `model_config = {"from_attributes": True}`. Remove standalone `model_config` from:

| Entity | Schemas with redundant `model_config` |
|---|---|
| Assets | `AssetCreate`, `AssetUpdate`, `AssetResponse`, `AssetBulkCreateRequest`, `AssetBulkDeleteRequest` |
| Sites | `SiteCreate`, `SiteUpdate`, `SiteResponse`, `BulkSiteCreate`, `BulkSiteUpdate`, `BulkSiteDelete` |
| Templates | `TemplateCreate`, `TemplateUpdate`, `TemplateResponse`, `TemplateBulkCreateRequest`, `TemplateBulkDeleteRequest` |
| Shipments | `ShipmentResponse` (uses `ConfigDict`) |
| Integrations | `IntegrationResponse` (uses `ConfigDict`) |

**Note:** `model_config` on `BulkCreateRequest` / `BulkDeleteRequest` wrappers is unnecessary — these are simple container models, not ORM-mapped.

---

## Rollout Order

1. **Add `CreateResponseSchemaMixin`** to `common/core_entity/schema_mixins.py`
2. **Simple entities** (no FKs, standard CRUD):
   - `products` → `suppliers` → `sites` → `integrations` → `onboarding_templates` → `tasks`
3. **FK entities** (require FK fields in schema):
   - `locations` → `storages` → `shipments` → `licenses` → `assets`
4. **Special entity**:
   - `events` (uses `CreateResponseSchemaMixin`, no Update/History)
5. **Run tests after each entity** to catch regressions

## Files Changed Summary

| File | Change |
|---|---|
| `common/core_entity/schema_mixins.py` | Add `CreateResponseSchemaMixin` |
| `services/hook_core/entities/assets/models.py` | Add `AssetSchema`, rewrite 4 Pydantic schemas |
| `services/hook_core/entities/products/models.py` | Add `ProductSchema`, rewrite 4 Pydantic schemas |
| `services/hook_core/entities/sites/models.py` | Add `SiteSchema`, rewrite 4 Pydantic schemas |
| `services/hook_core/entities/suppliers/models.py` | Add `SupplierSchema`, rewrite 4 Pydantic schemas |
| `services/hook_core/entities/locations/models.py` | Add `LocationSchema`, rewrite 4 Pydantic schemas |
| `services/hook_core/entities/storages/models.py` | Add `StorageSchema`, rewrite 4 Pydantic schemas |
| `services/hook_core/entities/shipments/models.py` | Add `ShipmentSchema`, rewrite 4 schemas, remove `ShipmentBulkUpdateItem` |
| `services/hook_core/entities/licenses/models.py` | Add `LicenseSchema`, rewrite 4 Pydantic schemas |
| `services/hook_core/entities/integrations/models.py` | Add `IntegrationSchema`, rewrite 4 schemas, remove `IntegrationBulkUpdateItem` |
| `services/hook_core/entities/onboarding_templates/models.py` | Add `TemplateSchema`, rewrite 4 Pydantic schemas |
| `services/hook_core/entities/tasks/models.py` | Add `TaskSchema`, rewrite 4 Pydantic schemas |
| `services/hook_core/entities/events/models.py` | Add `EventSchema`, rewrite 2 Pydantic schemas |
| `services/hook_core/entities/organizations/models.py` | **No changes** |

**Total:** 13 files modified. ~400 lines of duplicated field definitions removed.
