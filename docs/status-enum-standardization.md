# Status Enum Standardization

## Convention

All entity enums must use **PascalCase** for their string values:

| Standard | Example Values |
|---|---|
| Status Enums | `"Active"`, `"Pending"`, `"Archived"`, `"Inactive"`, `"Disabled"` |
| Source Enums | `"Manual"`, `"Jamf"`, `"JumpCloud"`, `"GoogleWorkspace"` |
| Other Enums | `"Create"`, `"Update"`, `"Success"`, `"Error"` |

### Standard Lifecycle States

| State | Value | Used by |
|---|---|---|
| Active | `"Active"` | `AbstractEntityHandler._active_status` |
| Pending | `"Pending"` | `AbstractEntityHandler._pending_status` |
| Archived | `"Archived"` | `SoftDeleteMixin._archived_status` |

`_pending_status` and `_active_status` are class attributes on `AbstractEntityHandler` — subclasses override them when their entity uses different values. `_archived_status` lives on `SoftDeleteMixin` (used by `DatabaseClient.delete`).

## Standardization Complete ✅

All enums across `services/hook_core/entities` have been standardized to PascalCase (2026-03-08).

### Updated Files

**Status Enums:**
- `services/hook_core/entities/licenses/models.py` — `LicenseStatus` (removed `_archived_status` override)
- `services/hook_core/entities/assets/models.py` — `AssetStatus`
- `services/hook_core/entities/tasks/models.py` — Removed `_archived_status` override
- `services/hook_core/entities/products/models.py` — `ProductStatus`
- `services/hook_core/entities/accounts/models.py` — `AccountStatus`
- `services/hook_core/entities/organizations/models.py` — `OrganizationStatus`
- `services/hook_core/entities/events/models.py` — `EventStatus`
- `services/hook_core/entities/sites/models.py` — `SiteStatus` (removed space from "Under Construction")
- `services/hook_core/entities/locations/models.py` — `LocationStatus` (removed space from "Under Construction")
- `services/hook_core/entities/onboarding_templates/models.py` — `TemplateType` (removed hyphens)

**Source Enums:**
- `services/hook_core/entities/products/models.py` — `ProductSource`
- `services/hook_core/entities/accounts/models.py` — `AccountSource`

**Central Enums:**
- `services/hook_core/enums.py` — `TaskStatus`, `TaskType`, `TaskOperation`, `TaskRecurrence`

**Other Enums:**
- `services/hook_core/entities/organizations/models.py` — `OrganizationRole`
- `services/hook_core/entities/events/models.py` — `EntityType`

### Already Compliant

These entities were already using PascalCase:
- `services/hook_core/entities/shipments/models.py` — `ShipmentStatus`
- `services/hook_core/entities/storages/models.py` — `StorageStatus`
- `services/hook_core/entities/suppliers/models.py` — `SupplierStatus`
- `services/hook_core/entities/integrations/models.py` — `IntegrationStatus`
- `services/hook_core/entities/licenses/models.py` — `LicenseSource`
- `services/hook_core/entities/assets/models.py` — `AssetSource`

## Next Steps

**Database Migration Required**: Existing database rows still contain old enum values (lowercase, UPPERCASE, etc.). You must either:

1. **Downgrade and recreate** (recommended for dev/staging):
   - Downgrade migrations to before enum-related changes
   - Drop and recreate schemas with new enum values
   - Re-seed data

2. **Data migration** (for production):
   - Create Alembic migration with UPDATE statements to convert old values to PascalCase
   - Example: `UPDATE licenses SET status = 'Active' WHERE status = 'active'`
