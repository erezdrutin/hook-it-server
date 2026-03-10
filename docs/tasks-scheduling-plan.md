# Task Scheduling System — Implementation Plan

## Implementation Status

✅ **COMPLETED (2026-03-07)**
- Database schema changes (task table restructure)
- Entity status enums updated with "Pending" status
- Task handler registry and execution logic
- AbstractEntityHandler deferred task creation
- All entity handlers configured with task_type
- Tests updated and passing
- Migration applied: `fe8ab7350591_initial_schema_with_updated_task_model.py`

🔄 **DEFERRED**
- pg_cron job setup (extension migration moved aside temporarily)
- Seed script updates
- Integration tests

---

## Overview

A cron-based task scheduling system that enables deferred entity operations and recurring background jobs. Tasks are created either explicitly (API) or implicitly (when entity CRUD requests include a future `modified_at`). A pg_cron job triggers `/entities/tasks/execute` every hour to process due tasks.

---

## 1. Enums (`services/hook_core/enums.py` — ✅ IMPLEMENTED)

Centralized enums shared across multiple modules.

```python
class TaskType(str, Enum):
    """What handler processes this task. Maps to TASK_HANDLER_REGISTRY."""
    ASSET = "asset"
    ACCOUNT = "account"
    PRODUCT = "product"
    SUPPLIER = "supplier"
    SITE = "site"
    LOCATION = "location"
    STORAGE = "storage"
    SHIPMENT = "shipment"
    LICENSE = "license"
    INTEGRATION = "integration"
    TEMPLATE = "template"

class TaskOperation(str, Enum):
    """What CRUD operation to replay when the task executes."""
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    SYNC = "sync"

class TaskRecurrence(str, Enum):
    """Whether the task runs once or keeps recurring."""
    ONE_TIME = "one_time"
    RECURRING = "recurring"
```

---

## 2. Task Model Changes (`services/hook_core/entities/tasks/models.py`)

### Current columns to REMOVE
- `entity_id` (UUID) — no longer needed; entity reference lives in `payload`
- `entity_type` (EntityType enum) — replaced by `task_type`
- `task_metadata` (JSONB) — replaced by `payload`
- `execute_at` (DateTime) — replaced by `schedule` cron expression

### Current TaskStatus to UPDATE
```python
class TaskStatus(str, Enum):
    PENDING = "PENDING"      # waiting to execute (one-time or recurring)
    SUCCESS = "SUCCESS"      # one-time task completed successfully
    ERROR = "ERROR"          # execution failed; recurring stops, needs manual re-enable
    ARCHIVED = "ARCHIVED"    # soft deleted
```
- Removed: `CANCELED` (use `ARCHIVED` instead)

### New columns
```python
class TaskColumns:
    task_type: TaskType          # from enums.py — routes to correct handler
    operation: TaskOperation     # from enums.py — CREATE/UPDATE/DELETE/SYNC
    recurrence: TaskRecurrence   # from enums.py — ONE_TIME/RECURRING
    payload: dict (JSONB)        # original request body / sync config
    schedule: str                # cron expression (e.g. "30 14 10 3 *" or "0 */6 * * *")
    status: TaskStatus           # PENDING/SUCCESS/ERROR/ARCHIVED
```

### Pydantic schemas update

```python
class TaskCreate(BaseModel):
    task_type: TaskType
    operation: TaskOperation
    recurrence: TaskRecurrence
    payload: dict
    schedule: str                # cron expression

class TaskUpdate(BaseModel):
    task_type: TaskType | None = None
    operation: TaskOperation | None = None
    recurrence: TaskRecurrence | None = None
    payload: dict | None = None
    schedule: str | None = None
    status: TaskStatus | None = None

class TaskResponse(BaseModel):
    model_config = {"from_attributes": True}
    id: uuid.UUID
    task_type: TaskType
    operation: TaskOperation
    recurrence: TaskRecurrence
    payload: dict
    schedule: str
    status: TaskStatus
    organization_id: uuid.UUID
    created_by: str
    created_at: datetime
    modified_by: str
    modified_at: datetime
```

### Derived values (NOT stored, computed when needed)
- **Last run**: `modified_at` from audit columns (updated after each execution)
- **Next run**: `croniter(schedule, modified_at).get_next()` — computed by FE or executor

---

## 3. Entity Status Enum Updates (migration)

Add `Pending` value to every entity status enum that lacks it.

| Entity | Status Enum | Has Pending? | Action |
|--------|------------|-------------|--------|
| Asset | `AssetStatus` | Yes (`Pending = "pending"`) | None |
| Account | `AccountStatus` | No | Add `PENDING = "Pending"` |
| Product | `ProductStatus` | No | Add `PENDING = "Pending"` |
| Supplier | `SupplierStatus` | No | Add `Pending = "Pending"` |
| Site | `SiteStatus` | No | Add `Pending = "Pending"` |
| Location | `LocationStatus` | No | Add `Pending = "Pending"` |
| Storage | `StorageStatus` | No | Add `Pending = "Pending"` |
| Shipment | `ShipmentStatus` | No | Add `Pending = "Pending"` |
| License | `LicenseStatus` | No | Add `pending = "pending"` |
| Integration | `IntegrationStatus` | No | Add `Pending = "Pending"` |
| Template | `TemplateStatus` | No | Add `Pending = "Pending"` |
| Organization | `OrganizationStatus` | No | Add `PENDING = "Pending"` |
| Event | `EventStatus` | Yes (`PENDING = "Pending"`) | None |

Note: follow existing casing conventions per entity (some use PascalCase values, some use lowercase).

---

## 4. AbstractEntityHandler Changes (`common/core_entity/handler.py`)

### 4a. Future `modified_at` interception

Each entity's update model needs an optional `modified_at: datetime | None = None` field. When present and in the future, the handler creates a task instead of applying the change.

Add to `AbstractEntityHandler`:

```python
# Class-level attribute — subclasses set to their TaskType value
task_type: TaskType | None = None

async def update(self, entity_id, data, organization_id, modified_by):
    payload = data.model_dump(exclude_unset=True)
    modified_at = payload.pop("modified_at", None)

    if modified_at and modified_at > datetime.utcnow():
        # Deferred update — create task, set entity status to Pending
        return await self._create_deferred_task(
            entity_id=entity_id,
            operation=TaskOperation.UPDATE,
            payload=payload,
            scheduled_at=modified_at,
            organization_id=organization_id,
            modified_by=modified_by,
        )

    # Immediate update — existing behavior
    record = await self.db_client.update(
        self.entity_model, entity_id, payload, organization_id, modified_by
    )
    return self.response_model.model_validate(record)
```

Similarly for `create()` and `delete()` — check for future `modified_at` and defer if needed.

### 4b. `_create_deferred_task` helper

```python
async def _create_deferred_task(self, entity_id, operation, payload, scheduled_at, organization_id, modified_by):
    """Create a task for deferred execution and set entity status to Pending."""
    from services.hook_core.entities.tasks.router import get_handler as get_task_handler

    # 1. Build cron expression from the target datetime
    cron_expr = f"{scheduled_at.minute} {scheduled_at.hour} {scheduled_at.day} {scheduled_at.month} *"

    # 2. Store entity_id in the payload so execute_tasks can find the target
    task_payload = {**payload, "entity_id": str(entity_id)} if entity_id else payload

    # 3. Create the task via TaskHandler
    task_data = TaskCreate(
        task_type=self.task_type,
        operation=operation,
        recurrence=TaskRecurrence.ONE_TIME,
        payload=task_payload,
        schedule=cron_expr,
    )
    task_handler = get_task_handler()
    task = await task_handler.create(task_data, organization_id, modified_by)

    # 4. Set entity status to "Pending" (don't apply any other changes)
    if entity_id:
        await self.db_client.update(
            self.entity_model, entity_id, {"status": "Pending"}, organization_id, modified_by
        )

    return task  # Return the created task to the caller
```

### 4c. `execute_tasks` method

```python
async def execute_tasks(self, tasks: list, organization_id: str) -> list[dict]:
    """Execute a batch of due tasks. Called by the /tasks/execute endpoint."""
    results = []
    for task in tasks:
        try:
            payload = dict(task.payload)
            entity_id = payload.pop("entity_id", None)

            if task.operation == TaskOperation.CREATE:
                # Reconstruct Pydantic model from payload, call self.create()
                await self.create(
                    self.create_model(**payload), organization_id, "system"
                )
            elif task.operation == TaskOperation.UPDATE:
                # Reconstruct Pydantic model from payload, call self.update()
                await self.update(
                    uuid.UUID(entity_id),
                    self.update_model(**payload),
                    organization_id,
                    "system",
                )
            elif task.operation == TaskOperation.DELETE:
                await self.delete(uuid.UUID(entity_id), organization_id, "system")

            results.append({"task_id": str(task.id), "status": "SUCCESS"})
        except Exception as exc:
            results.append({"task_id": str(task.id), "status": "ERROR", "error": str(exc)})
    return results
```

**Important**: `execute_tasks` calls `self.update()` which itself checks for future `modified_at`. Since the replayed payload won't contain a future `modified_at` (it was already popped during deferral), this won't create an infinite loop.

### 4d. Subclass requirements

Each entity handler subclass must set:
```python
class AssetHandler(AbstractEntityHandler):
    task_type = TaskType.ASSET  # maps this handler to its task type
    ...
```

Each entity's update model must add:
```python
class AssetUpdate(BaseModel):
    ...
    modified_at: datetime | None = None  # enables deferred scheduling
```

---

## 5. Task Handler Registry (`services/hook_core/entities/tasks/registry.py` — NEW FILE)

Maps `TaskType` to the getter function for the corresponding entity handler.

```python
from common.core_entity.enums import TaskType

# Lazy imports to avoid circular dependencies
TASK_HANDLER_REGISTRY: dict[TaskType, callable] = {}

def register_handlers():
    """Called after all handlers are initialized (in init_all_handlers)."""
    from services.hook_core.entities.assets.router import get_handler as get_assets
    from services.hook_core.entities.accounts.router import get_handler as get_accounts
    from services.hook_core.entities.products.router import get_handler as get_products
    from services.hook_core.entities.suppliers.router import get_handler as get_suppliers
    from services.hook_core.entities.sites.router import get_handler as get_sites
    from services.hook_core.entities.locations.router import get_handler as get_locations
    from services.hook_core.entities.storages.router import get_handler as get_storages
    from services.hook_core.entities.shipments.router import get_handler as get_shipments
    from services.hook_core.entities.licenses.router import get_handler as get_licenses
    from services.hook_core.entities.integrations.router import get_handler as get_integrations
    from services.hook_core.entities.onboarding_templates.router import get_handler as get_templates

    TASK_HANDLER_REGISTRY.update({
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
    })
```

### Wire up in `entities/__init__.py`

```python
def init_all_handlers(db_client: DatabaseClient) -> None:
    # ... existing init calls ...
    from services.hook_core.entities.tasks.registry import register_handlers
    register_handlers()
```

---

## 6. Task Execute Endpoint (`services/hook_core/entities/tasks/router.py`)

Add `POST /execute` to the tasks router (mounted at `/entities/tasks/execute`). Requires API key authentication.

```python
from common.webserver.security import api_key_auth

@router.post("/execute", dependencies=[Depends(api_key_auth)])
async def execute_due_tasks(request: Request):
    """Called by pg_cron every hour. Requires API key authentication."""
    handler = get_handler()
    results = await handler.execute_due_tasks()
    return {"executed": len(results), "results": results}
```

### TaskHandler.execute_due_tasks (`services/hook_core/entities/tasks/handler.py`)

```python
async def execute_due_tasks(self) -> list[dict]:
    """Fetch all due tasks, group by (org, type), dispatch to entity handlers per org."""
    from croniter import croniter
    from services.hook_core.entities.tasks.registry import TASK_HANDLER_REGISTRY

    # 1. Fetch all PENDING tasks (cross-org query)
    all_pending = await self._list_all_pending()

    # 2. Filter to due tasks based on cron schedule
    now = datetime.utcnow()
    due_tasks = [
        t for t in all_pending
        if croniter(t.schedule, t.modified_at).get_next(datetime) <= now
    ]

    # 3. Group by (organization_id, task_type)
    from itertools import groupby
    from operator import attrgetter
    due_tasks.sort(key=lambda t: (t.organization_id, t.task_type))
    grouped = groupby(due_tasks, key=lambda t: (t.organization_id, t.task_type))

    # 4. Dispatch to entity handlers per org
    all_results = []
    for (org_id, task_type), tasks in grouped:
        task_list = list(tasks)
        handler_getter = TASK_HANDLER_REGISTRY.get(TaskType(task_type))
        if not handler_getter:
            all_results.extend(
                {"task_id": str(t.id), "status": "ERROR", "error": f"No handler for {task_type}"}
                for t in task_list
            )
            continue

        entity_handler = handler_getter()
        results = await entity_handler.execute_tasks(task_list, str(org_id))
        all_results.extend(results)

    # 5. Update task statuses
    for result in all_results:
        task = next((t for t in due_tasks if str(t.id) == result["task_id"]), None)
        if not task:
            continue

        if result["status"] == "SUCCESS":
            new_status = TaskStatus.SUCCESS if task.recurrence == TaskRecurrence.ONE_TIME else TaskStatus.PENDING
        else:
            new_status = TaskStatus.ERROR

        await self.db_client.update(
            self.entity_model, uuid.UUID(result["task_id"]),
            {"status": new_status}, str(task.organization_id), "system"
        )

    return all_results

async def _list_all_pending(self) -> list:
    """Fetch all PENDING tasks across all organizations."""
    async with self.db_client.session() as session:
        result = await session.execute(
            select(self.entity_model).where(self.entity_model.status == TaskStatus.PENDING)
        )
        return result.scalars().all()
```

---

## 7. pg_cron Migration

New alembic migration (or extend existing `12b6a816617e`):

```sql
-- Schedule hourly task execution with API key
SELECT cron.schedule(
    'execute-pending-tasks',
    '0 * * * *',
    $$
    SELECT net.http_post(
        url := 'http://localhost:8001/entities/tasks/execute',
        headers := '{"Content-Type": "application/json", "X-API-Key": "YOUR_API_KEY_HERE"}'::jsonb,
        body := '{}'::jsonb
    );
    $$
);
```

Note: Replace `YOUR_API_KEY_HERE` with actual API key from settings.

---

## 8. Database Migration (new alembic revision)

Single migration covering all schema changes:

### 8a. Task table — drop old columns, add new
```sql
-- Drop old columns
ALTER TABLE task DROP COLUMN entity_id;
ALTER TABLE task DROP COLUMN entity_type;
ALTER TABLE task DROP COLUMN metadata;
ALTER TABLE task DROP COLUMN execute_at;

-- Drop old enum
DROP TYPE IF EXISTS task_status;

-- Create new enums
CREATE TYPE task_type AS ENUM ('asset','account','product','supplier','site','location','storage','shipment','license','integration','template');
CREATE TYPE task_operation AS ENUM ('create','update','delete','sync');
CREATE TYPE task_recurrence AS ENUM ('one_time','recurring');
CREATE TYPE task_status AS ENUM ('PENDING','SUCCESS','ERROR','ARCHIVED');

-- Add new columns
ALTER TABLE task ADD COLUMN task_type task_type NOT NULL;
ALTER TABLE task ADD COLUMN operation task_operation NOT NULL;
ALTER TABLE task ADD COLUMN recurrence task_recurrence NOT NULL DEFAULT 'one_time';
ALTER TABLE task ADD COLUMN payload JSONB NOT NULL DEFAULT '{}';
ALTER TABLE task ADD COLUMN schedule VARCHAR(64) NOT NULL;
ALTER TABLE task ALTER COLUMN status TYPE task_status USING status::text::task_status;
```

### 8b. Task history table — mirror changes

Apply same column changes to `task_history`.

### 8c. Entity status enums — add Pending

For each entity that lacks "Pending" in its status enum (standardized to PascalCase "Pending"):
```sql
ALTER TYPE account_status ADD VALUE IF NOT EXISTS 'Pending';
ALTER TYPE productstatus ADD VALUE IF NOT EXISTS 'Pending';
ALTER TYPE supplierstatus ADD VALUE IF NOT EXISTS 'Pending';
ALTER TYPE sitestatus ADD VALUE IF NOT EXISTS 'Pending';
ALTER TYPE locationstatus ADD VALUE IF NOT EXISTS 'Pending';
ALTER TYPE storagestatus ADD VALUE IF NOT EXISTS 'Pending';
ALTER TYPE shipmentstatus ADD VALUE IF NOT EXISTS 'Pending';
ALTER TYPE licensestatus ADD VALUE IF NOT EXISTS 'Pending';
ALTER TYPE integrationstatus ADD VALUE IF NOT EXISTS 'Pending';
ALTER TYPE templatestatus ADD VALUE IF NOT EXISTS 'Pending';
ALTER TYPE organizationstatus ADD VALUE IF NOT EXISTS 'Pending';
```

Note: actual enum type names in Postgres may differ — verify via `\dT+` or check existing migration.

---

## 9. Update Models — Add `modified_at` Field

Each entity's update Pydantic model (e.g., `AssetUpdate`, `AccountUpdate`) must add:

```python
modified_at: datetime | None = None
```

This allows FE to send a future `modified_at` to trigger deferred scheduling.

Full list of update models to modify:
- `services/hook_core/entities/assets/models.py` → `AssetUpdate`
- `services/hook_core/entities/accounts/models.py` → `AccountUpdate`
- `services/hook_core/entities/products/models.py` → `ProductUpdate`
- `services/hook_core/entities/suppliers/models.py` → `SupplierUpdate`
- `services/hook_core/entities/sites/models.py` → `SiteUpdate`
- `services/hook_core/entities/locations/models.py` → `LocationUpdate`
- `services/hook_core/entities/storages/models.py` → `StorageUpdate`
- `services/hook_core/entities/shipments/models.py` → `ShipmentUpdate`
- `services/hook_core/entities/licenses/models.py` → `LicenseUpdate`
- `services/hook_core/entities/integrations/models.py` → `IntegrationUpdate`
- `services/hook_core/entities/onboarding_templates/models.py` → `TemplateUpdate`

---

## 10. Seed Script Updates (`services/hook_core/scripts/seed.py`)

Update `gen_tasks()` to produce new schema fields:
- `task_type` instead of `entity_type`
- `operation` instead of action in metadata
- `recurrence` (ONE_TIME or RECURRING)
- `payload` instead of `task_metadata`
- `schedule` (cron expression) instead of `execute_at`

---

## 11. Test Updates

### `services/hook_core/entities/tasks/test_handler.py`
- Update test factories to use new schema fields
- Add tests for `execute_due_tasks` flow
- Add tests for one-time vs recurring behavior

### `common/core_entity/test_handler.py` (new or extend existing)
- Test future `modified_at` interception
- Test that deferred update creates a task
- Test that deferred update sets entity status to Pending
- Test that `execute_tasks` replays operations correctly

### `services/hook_core/test_integration.py`
- Update commented-out task tests to use new schema

---

## 12. Dependencies

Add `croniter` to `services/hook_core/requirements.txt`:
```
croniter>=2.0.0
```

---

## File Change Summary

| File | Action | Description |
|------|--------|-------------|
| `services/hook_core/enums.py` | CREATE | TaskType, TaskOperation, TaskRecurrence enums |
| `services/hook_core/entities/tasks/models.py` | MODIFY | New schema: task_type, operation, recurrence, payload, schedule; update TaskStatus |
| `services/hook_core/entities/tasks/handler.py` | MODIFY | Add `execute_due_tasks()` method |
| `services/hook_core/entities/tasks/router.py` | MODIFY | Add `POST /execute` endpoint |
| `services/hook_core/entities/tasks/registry.py` | CREATE | TASK_HANDLER_REGISTRY + register_handlers() |
| `services/hook_core/entities/tasks/changelog_engine.py` | MODIFY | Update field mappings for new columns |
| `services/hook_core/entities/__init__.py` | MODIFY | Call `register_handlers()` after init |
| `common/core_entity/handler.py` | MODIFY | Add task_type attr, future modified_at interception, _create_deferred_task(), execute_tasks() |
| `services/hook_core/entities/*/models.py` (11 files) | MODIFY | Add Pending to status enums + modified_at to update models |
| `services/hook_core/entities/*/handler.py` (11 files) | MODIFY | Set `task_type = TaskType.X` class attribute |
| `services/hook_core/scripts/seed.py` | MODIFY | Update gen_tasks() for new schema |
| `services/hook_core/entities/tasks/test_handler.py` | MODIFY | Update tests for new schema + execution flow |
| `services/hook_core/requirements.txt` | MODIFY | Add croniter |
| New alembic migration | CREATE | Task table restructure + entity status enum additions |
| Existing pg_cron migration | MODIFY | Add hourly schedule for /entities/tasks/execute |

---

## Execution Flow Diagrams

### Deferred Entity Update
```
FE sends PATCH /entities/assets/{id} with modified_at="2026-03-10T14:30"
  |
  v
AbstractEntityHandler.update() detects future modified_at
  |
  v
Creates Task:
  task_type=ASSET, operation=UPDATE, recurrence=ONE_TIME
  payload={"status": "custody", "entity_id": "<id>"}
  schedule="30 14 10 3 *"
  status=PENDING
  |
  v
Sets Asset.status = "Pending" (no other changes applied)
  |
  v
Returns created Task to FE
```

### Task Execution (hourly pg_cron)
```
pg_cron fires POST /entities/tasks/execute
  |
  v
TaskHandler.execute_due_tasks()
  |
  v
Fetch all PENDING tasks
  |
  v
For each task: croniter(schedule, modified_at).get_next() <= now()?
  |
  v (due tasks only)
Group by task_type
  |
  v
For each group: look up handler from TASK_HANDLER_REGISTRY
  |
  v
handler.execute_tasks(tasks, org_id)
  |
  v
Replays original CRUD operation from payload
  |
  v
Update task status:
  - ONE_TIME + success → SUCCESS
  - RECURRING + success → PENDING (stays for next cycle)
  - failure → ERROR
```

### Recurring Sync Task
```
Admin creates task via POST /entities/tasks/:
  task_type=INTEGRATION, operation=SYNC, recurrence=RECURRING
  payload={"integration_id": "...", "source": "jamf"}
  schedule="0 */6 * * *"
  status=PENDING
  |
  v
Every 6 hours, execute_due_tasks() picks it up
  |
  v
IntegrationHandler.execute_tasks() runs sync logic
  |
  v
modified_at updated → next croniter cycle computed from new modified_at
  |
  v
Status stays PENDING (recurring). On error → ERROR (stops).
```
