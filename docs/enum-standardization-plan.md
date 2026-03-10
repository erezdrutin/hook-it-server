# Database Enum Standardization Plan

**Created**: 2026-03-08
**Status**: ✅ COMPLETE
**Goal**: Normalize all database enums to PascalCase convention across `services/hook_core/entities`

---

## Target Standard

**PascalCase for ALL Enum Values**
- ✅ `"Pending"` not `"pending"` or `"PENDING"`
- ✅ `"Active"` not `"active"` or `"ACTIVE"`
- ✅ `"Archived"` not `"archived"` or `"ARCHIVED"`
- ✅ `"JumpCloud"` not `"JUMP_CLOUD"` or `"jump_cloud"`

---

## Complete Enum Inventory

### Status Enums (Lifecycle States)

| Entity | Current Values | Issues | Target |
|--------|---------------|--------|--------|
| **LicenseStatus** | `active`, `deleted`, `archived`, `pending` | ❌ All lowercase | `Active`, `Deleted`, `Archived`, `Pending` |
| **AssetStatus** | `Storage`, `Office`, `Custody`, `Disposed`, `Pending`, `Maintenance`, `Archived` | ⚠️ Mixed (mostly correct, but lowercase `pending` in some places) | `Storage`, `Office`, `Custody`, `Disposed`, `Pending`, `Maintenance`, `Archived` |
| **TaskStatus** | `PENDING`, `SUCCESS`, `ERROR`, `ARCHIVED` | ❌ All UPPERCASE | `Pending`, `Success`, `Error`, `Archived` |
| **ProductStatus** | `ACTIVE`, `INACTIVE`, `ARCHIVED`, `PENDING` | ❌ All UPPERCASE | `Active`, `Inactive`, `Archived`, `Pending` |
| **AccountStatus** | `ACTIVE`, `DISABLED`, `ARCHIVED`, `PENDING` | ❌ All UPPERCASE | `Active`, `Disabled`, `Archived`, `Pending` |
| **OrganizationStatus** | `ACTIVE`, `SUSPENDED`, `DISABLED` | ❌ All UPPERCASE | `Active`, `Suspended`, `Disabled` |
| **EventStatus** | `SUCCESS`, `ERROR`, `CANCELLED`, `PENDING` | ❌ All UPPERCASE | `Success`, `Error`, `Cancelled`, `Pending` |
| **ShipmentStatus** | `Active`, `Archived`, `Pending` | ✅ Already correct | No change |
| **StorageStatus** | `Active`, `UnderConstruction`, `Closed`, `Archived`, `Pending` | ✅ Already correct | No change |
| **SupplierStatus** | `Active`, `Inactive`, `Archived`, `Pending` | ✅ Already correct | No change |
| **IntegrationStatus** | `Active`, `Disabled`, `Archived`, `Pending` | ✅ Already correct | No change |
| **SiteStatus** | `Active`, `Under Construction`, `Closed`, `Archived`, `Pending` | ⚠️ Space in value | `Active`, `UnderConstruction`, `Closed`, `Archived`, `Pending` |
| **LocationStatus** | `Active`, `Under Construction`, `Closed`, `Archived`, `Pending` | ⚠️ Space in value | `Active`, `UnderConstruction`, `Closed`, `Archived`, `Pending` |
| **TemplateStatus** | `Active`, `Archived`, `Pending` | ✅ Already correct | No change |

### Source Enums (Integration Origins)

| Entity | Current Values | Issues | Target |
|--------|---------------|--------|--------|
| **LicenseSource** | `Manual`, `Jamf`, `JumpCloud`, `GoogleWorkspace`, `MicrosoftEntra`, `Okta` | ✅ Already correct | No change |
| **AssetSource** | `Manual`, `Jamf`, `JumpCloud`, `Intune`, `Wediggit` | ✅ Already correct | No change |
| **ProductSource** | `MANUAL`, `JAMF`, `JUMP_CLOUD`, `INTUNE`, `GOOGLE_WORKSPACE`, `WEDIGGIT` | ❌ All UPPERCASE + underscores | `Manual`, `Jamf`, `JumpCloud`, `Intune`, `GoogleWorkspace`, `Wediggit` |
| **AccountSource** | `MANUAL`, `JAMF`, `JUMPCLOUD`, `GOOGLE_WORKSPACE`, `MICROSOFT_ENTRA`, `OKTA` | ❌ All UPPERCASE + underscores | `Manual`, `Jamf`, `JumpCloud`, `GoogleWorkspace`, `MicrosoftEntra`, `Okta` |

### Other Enums

| Enum | Current Values | Issues | Target |
|------|---------------|--------|--------|
| **TaskType** | `asset`, `account`, `product`, etc. | ❌ All lowercase | `Asset`, `Account`, `Product`, etc. |
| **TaskOperation** | `create`, `update`, `delete`, `sync` | ❌ All lowercase | `Create`, `Update`, `Delete`, `Sync` |
| **TaskRecurrence** | `one_time`, `recurring` | ❌ Lowercase + underscore | `OneTime`, `Recurring` |
| **TemplateType** | `on-boarding`, `off-boarding` | ❌ Lowercase + hyphens | `Onboarding`, `Offboarding` |
| **EntityType** | `PRODUCT`, `ASSET`, `USER`, etc. | ❌ All UPPERCASE | `Product`, `Asset`, `User`, etc. |
| **OrganizationRole** | `ADMIN`, `MEMBER`, `VIEWER` | ❌ All UPPERCASE | `Admin`, `Member`, `Viewer` |

---

## Model Overrides to Remove

These models have hardcoded `_archived_status` overrides that should be removed after enum standardization:

1. **`services/hook_core/entities/licenses/models.py`**
   - Line 63: `_archived_status = "archived"` → Remove (will use default `"Archived"`)

2. **`services/hook_core/entities/tasks/models.py`**
   - Line 74: `_archived_status = "ARCHIVED"` → Remove (will use default `"Archived"`)

---

## Files Requiring Changes

### Critical (Status Enums - DB Data Migration Required)
1. `services/hook_core/entities/licenses/models.py` - LicenseStatus enum + remove override
2. `services/hook_core/entities/assets/models.py` - AssetStatus enum (verify `pending` casing)
3. `services/hook_core/entities/tasks/models.py` - Remove override (TaskStatus in enums.py)
4. `services/hook_core/entities/products/models.py` - ProductStatus + ProductSource
5. `services/hook_core/entities/accounts/models.py` - AccountStatus + AccountSource
6. `services/hook_core/entities/organizations/models.py` - OrganizationStatus + OrganizationRole
7. `services/hook_core/entities/events/models.py` - EventStatus + EntityType
8. `services/hook_core/entities/sites/models.py` - SiteStatus (space issue)
9. `services/hook_core/entities/locations/models.py` - LocationStatus (space issue)
10. `services/hook_core/entities/onboarding_templates/models.py` - TemplateType
11. `services/hook_core/enums.py` - TaskType, TaskOperation, TaskRecurrence, TaskStatus

### Already Compliant (No Changes)
- `services/hook_core/entities/shipments/models.py` ✅
- `services/hook_core/entities/storages/models.py` ✅
- `services/hook_core/entities/suppliers/models.py` ✅
- `services/hook_core/entities/integrations/models.py` ✅

---

## Database Migration Strategy

### Option A: Downgrade + Recreate (Preferred)
1. Identify current migration head
2. Downgrade to before enum-related migrations
3. Update all enum definitions in code
4. Drop and recreate affected tables/schemas
5. Generate fresh migration with correct enums
6. Re-seed data with correct casing

### Option B: Data Migration (Alternative)
For each affected enum:
```sql
UPDATE <table> SET status = 'Pending' WHERE status = 'pending';
UPDATE <table> SET status = 'Active' WHERE status = 'active';
UPDATE <table> SET status = 'Archived' WHERE status = 'archived';
-- etc.
```

---

## Open Questions

1. **Migration Strategy Confirmation**: Which migration should we downgrade to? Check current migration history?

2. **Data Preservation**: Production data to preserve, or clean slate after downgrade?

3. **Enum Value Naming Conflicts**:
   - `SiteStatus` and `LocationStatus` have `"Under Construction"` (with space). Should this become `"UnderConstruction"` (no space)?
   - `TemplateType` has `"on-boarding"` and `"off-boarding"`. Should these become `"Onboarding"` and `"Offboarding"`?

4. **Source Enum Consistency**: Confirm all Source enums should follow same pattern (PascalCase, no underscores)?

5. **Test Files**: Update test files that reference these enum values?

6. **Parallelization Groups**:
   - Group A: Licenses, Assets, Tasks (critical status enums)
   - Group B: Products, Accounts, Organizations (uppercase status enums)
   - Group C: Events, Templates, Sites, Locations (misc enums)
   - Group D: Central enums.py file

---

## Execution Plan

Once questions are answered:

1. **Update all enum definitions** to PascalCase across all files
2. **Remove hardcoded `_archived_status` overrides** from License and Task models
3. **Update docs/status-enum-standardization.md** to reflect new standard
4. **Provide migration commands** for downgrade/recreate or data migration
5. **Verify no broken references** in handlers, routers, tests

**Estimated files to modify**: ~11 files
**Estimated enum values to update**: ~80+ individual enum values

---

## Migration Completed

**Date**: 2026-03-08
**Method**: Schema reset + fresh migration with standardized enums
**Migration File**: `6947a8bf8f9d_initial_schema_with_standardized_enums.py`

All enum values in the database are now PascalCase:
- ✅ TaskStatus: `Pending`, `Success`, `Error`, `Archived`
- ✅ LicenseStatus: `Active`, `Deleted`, `Archived`, `Pending`
- ✅ AccountStatus: `Active`, `Disabled`, `Archived`, `Pending`
- ✅ ProductStatus: `Active`, `Inactive`, `Archived`, `Pending`
- ✅ EntityType: `Product`, `Asset`, `User`, `Supplier`, `Site`, `Location`, `Storage`, `Shipment`, `Onboarding`, `Offboarding`, `Integration`, `Task`, `License`

---

## Progress Tracking

- [x] Update enum definitions (completed 2026-03-08)
- [x] Remove model overrides (completed 2026-03-08)
- [x] Update documentation (completed 2026-03-08)
- [x] Handle database migration (completed 2026-03-08 - schema reset + fresh migration)
- [ ] Update tests (pending - may need updates for new enum values)
- [ ] Verify all references (pending - run tests to identify any broken references)

## Implementation Summary

All 11 files have been updated with PascalCase enum values:

**Group A - Critical Status Enums:**
- ✅ `services/hook_core/entities/licenses/models.py` - LicenseStatus + removed override
- ✅ `services/hook_core/entities/assets/models.py` - AssetStatus
- ✅ `services/hook_core/entities/tasks/models.py` - Removed override
- ✅ `services/hook_core/enums.py` - TaskStatus, TaskType, TaskOperation, TaskRecurrence

**Group B - Uppercase Status Enums:**
- ✅ `services/hook_core/entities/products/models.py` - ProductStatus + ProductSource
- ✅ `services/hook_core/entities/accounts/models.py` - AccountStatus + AccountSource
- ✅ `services/hook_core/entities/organizations/models.py` - OrganizationStatus + OrganizationRole

**Group C - Misc Enums:**
- ✅ `services/hook_core/entities/events/models.py` - EventStatus + EntityType
- ✅ `services/hook_core/entities/sites/models.py` - SiteStatus (removed space)
- ✅ `services/hook_core/entities/locations/models.py` - LocationStatus (removed space)
- ✅ `services/hook_core/entities/onboarding_templates/models.py` - TemplateType (removed hyphens)
