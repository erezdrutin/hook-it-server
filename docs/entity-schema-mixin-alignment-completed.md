# Entity Schema Mixin Alignment - Completed

## Summary

Successfully aligned all entity `models.py` files with the **accounts pattern** — a single `XxxSchema` base class composed with `common/core_entity/schema_mixins.py` mixins.

## Changes Made

### 1. Added New Mixin
**File:** `common/core_entity/schema_mixins.py`
- Added `CreateResponseSchemaMixin` for immutable entities (Events)
- Provides: `id`, `organization_id`, `created_by`, `created_at` (no modified fields)

### 2. Updated Entities

All entities now follow the pattern:
```python
class XxxSchema(BaseModel):
    # All entity-specific fields

class XxxCreate(XxxSchema, ModifiedAtSchemaMixin):
    pass

class XxxUpdate(IdSchemaMixin, BaseUpdateModel, XxxSchema, ModifiedAtSchemaMixin):
    pass

class XxxResponse(XxxSchema, ResponseSchemaMixin):
    pass

class XxxHistoryResponse(XxxSchema, HistoryResponseSchemaMixin):
    pass
```

#### Entities Updated (12 total):

1. **Products** (`services/hook_core/entities/products/models.py`)
   - Added `ProductSchema` with: source, source_id, name, sku, description, status, brand, tags, image_url
   - Removed manual field duplication

2. **Sites** (`services/hook_core/entities/sites/models.py`)
   - Added `SiteSchema` with: name, address, country, city, status, tags, work_hours, image_url, notes
   - Removed individual `model_config` declarations

3. **Suppliers** (`services/hook_core/entities/suppliers/models.py`)
   - Added `SupplierSchema` with: name, address, country, notes, status, tags, work_hours, image_url, contacts
   - Kept `SupplierBulkUpdateItem` (hand-written subset)

4. **Integrations** (`services/hook_core/entities/integrations/models.py`)
   - Added `IntegrationSchema` with: provider_id, connection_id, status, integration_metadata
   - **Removed** `IntegrationBulkUpdateItem` (redundant - Update now has id)
   - Removed `ConfigDict` import

5. **Locations** (`services/hook_core/entities/locations/models.py`)
   - Added `LocationSchema` with: site_id (FK), name, address, status, tags, image_url, notes
   - Kept `LocationBulkUpdateItem` (hand-written subset)

6. **Storages** (`services/hook_core/entities/storages/models.py`)
   - Added `StorageSchema` with: site_id (FK), name, address, status, tags, image_url, notes
   - Kept `StorageBulkUpdateItem` (hand-written subset)

7. **Licenses** (`services/hook_core/entities/licenses/models.py`)
   - Added `LicenseSchema` with: product_id (FK), account_id (FK), source, status, renewal_date, tags
   - Kept `LicenseBulkUpdateItem` (hand-written subset)

8. **Onboarding Templates** (`services/hook_core/entities/onboarding_templates/models.py`)
   - Added `TemplateSchema` with: name, description, template_type, tags, items, status
   - Removed `model_config` from bulk request wrappers

9. **Shipments** (`services/hook_core/entities/shipments/models.py`)
   - Added `ShipmentSchema` with: date, site_id (FK), supplier_id (FK), receiver_id (FK), image_url, notes, tags, shipment_number, status
   - **Removed** `ShipmentBulkUpdateItem` (redundant - Update now has id)
   - Removed `ConfigDict` import

10. **Tasks** (`services/hook_core/entities/tasks/models.py`)
    - Added `TaskSchema` with: task_type, operation, recurrence, payload, schedule, status
    - Added `ModifiedAtSchemaMixin` to `TaskUpdate` (new - for deferred scheduling consistency)

11. **Assets** (`services/hook_core/entities/assets/models.py`)
    - Added `AssetSchema` with ALL fields including FKs: product_id, supplier_id, shipment_id, site_id, location_id, storage_id, account_id, source, source_id, serial, cost, tags, status, checkin_date, checkout_date, image_url, warranties
    - Most complex entity with 7 FK fields

12. **Events** (`services/hook_core/entities/events/models.py`) - **Special Case**
    - Added `EventSchema` with: name, description, entity_type, entity_ids, status
    - Uses `CreateResponseSchemaMixin` (not `ResponseSchemaMixin`)
    - No `ModifiedAtSchemaMixin` on Create (events don't support deferred scheduling)
    - No Update or History schemas (events are immutable)

### 3. Removed Classes

- `IntegrationBulkUpdateItem` - redundant (Update now has id via IdSchemaMixin)
- `ShipmentBulkUpdateItem` - redundant (Update now has id via IdSchemaMixin)

### 4. Benefits Achieved

- **~400 lines of duplicated field definitions removed**
- **Consistent pattern** across all entities
- **Automatic optional fields** in Update schemas via `BaseUpdateModel` metaclass
- **Centralized audit fields** via mixins
- **Type safety** maintained throughout
- **FK fields handled correctly** - required in Create, optional in Update

## Test Results

All 257 entity tests passed successfully:
```
============================= 257 passed in 0.53s ==============================
```

## Files Changed

| File | Lines Changed | Type |
|------|---------------|------|
| `common/core_entity/schema_mixins.py` | +5 | New mixin |
| `services/hook_core/entities/assets/models.py` | ~80 | Refactor |
| `services/hook_core/entities/products/models.py` | ~40 | Refactor |
| `services/hook_core/entities/sites/models.py` | ~50 | Refactor |
| `services/hook_core/entities/suppliers/models.py` | ~50 | Refactor |
| `services/hook_core/entities/locations/models.py` | ~40 | Refactor |
| `services/hook_core/entities/storages/models.py` | ~40 | Refactor |
| `services/hook_core/entities/shipments/models.py` | ~60 | Refactor |
| `services/hook_core/entities/licenses/models.py` | ~40 | Refactor |
| `services/hook_core/entities/integrations/models.py` | ~40 | Refactor |
| `services/hook_core/entities/onboarding_templates/models.py` | ~50 | Refactor |
| `services/hook_core/entities/tasks/models.py` | ~40 | Refactor |
| `services/hook_core/entities/events/models.py` | ~30 | Refactor |

**Total:** 13 files modified, ~565 lines refactored

## Pattern Compliance

All entities now follow the exact same pattern as `accounts`:
- ✅ Single `XxxSchema` base class with all entity fields
- ✅ `XxxCreate` = Schema + ModifiedAtSchemaMixin
- ✅ `XxxUpdate` = IdSchemaMixin + BaseUpdateModel + Schema + ModifiedAtSchemaMixin
- ✅ `XxxResponse` = Schema + ResponseSchemaMixin
- ✅ `XxxHistoryResponse` = Schema + HistoryResponseSchemaMixin
- ✅ No manual `model_config` declarations
- ✅ No manual audit field declarations
- ✅ FK fields included in base schema

## Special Cases Handled

1. **Events** - Immutable entities use `CreateResponseSchemaMixin`
2. **FK Fields** - Required in Create, automatically optional in Update via `BaseUpdateModel`
3. **BulkUpdateItem** - Removed where redundant, kept where intentionally different
4. **Deferred Scheduling** - All Update schemas now support `modified_at` for task scheduling

## Next Steps

None required. All entities are now aligned with the accounts pattern.
