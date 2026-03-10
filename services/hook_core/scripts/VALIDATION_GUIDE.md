# Task Scheduling System - Manual Validation Guide

## Prerequisites

1. Start the hook_core service:
   ```bash
   cd services/hook_core
   python main.py
   ```

2. Get your API key from `.env`:
   ```bash
   grep VALID_API_KEYS .env
   ```

3. Get an organization ID (or create one if needed)

## Validation Steps

### 1. Create a Task Directly

```bash
curl -X POST http://localhost:8001/entities/tasks \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_API_KEY" \
  -H "X-Organization-Id: YOUR_ORG_ID" \
  -d '{
    "task_type": "asset",
    "operation": "create",
    "recurrence": "one_time",
    "payload": {"name": "Test Asset", "status": "Active"},
    "schedule": "30 14 10 3 *"
  }'
```

Expected: Task created with status `PENDING`

### 2. Create Asset with Future modified_at (Deferred Update)

First, create an asset:
```bash
curl -X POST http://localhost:8001/entities/assets \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_API_KEY" \
  -H "X-Organization-Id: YOUR_ORG_ID" \
  -d '{
    "name": "Test Asset",
    "status": "Active",
    "asset_type": "Laptop"
  }'
```

Save the asset ID, then update it with a future `modified_at`:
```bash
# Replace ASSET_ID and use a future timestamp
curl -X PATCH http://localhost:8001/entities/assets/ASSET_ID \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_API_KEY" \
  -H "X-Organization-Id: YOUR_ORG_ID" \
  -d '{
    "status": "Disabled",
    "modified_at": "2026-03-08T12:00:00Z"
  }'
```

Expected:
- Returns a Task object (not the asset)
- Asset status changed to `Pending`
- Task created with the update payload

### 3. List Pending Tasks

```bash
curl -X GET "http://localhost:8001/entities/tasks?status=PENDING" \
  -H "X-API-Key: YOUR_API_KEY" \
  -H "X-Organization-Id: YOUR_ORG_ID"
```

Expected: List of all pending tasks

### 4. Execute Tasks Manually

```bash
curl -X POST http://localhost:8001/entities/tasks/execute \
  -H "X-API-Key: YOUR_API_KEY" \
  -H "X-Organization-Id: YOUR_ORG_ID"
```

Expected:
- Returns `{"executed": N, "results": [...]}`
- Tasks with past schedules will execute
- Tasks with future schedules will remain PENDING

### 5. Create Task with Past Schedule (Immediate Execution)

```bash
# Use a past date/time in the schedule
curl -X POST http://localhost:8001/entities/tasks \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_API_KEY" \
  -H "X-Organization-Id: YOUR_ORG_ID" \
  -d '{
    "task_type": "account",
    "operation": "update",
    "recurrence": "one_time",
    "payload": {"entity_id": "SOME_ENTITY_ID", "status": "Active"},
    "schedule": "0 0 1 1 *"
  }'
```

Then execute:
```bash
curl -X POST http://localhost:8001/entities/tasks/execute \
  -H "X-API-Key: YOUR_API_KEY" \
  -H "X-Organization-Id: YOUR_ORG_ID"
```

Expected: Task executes and status changes to `SUCCESS`

## Automated Validation Script

Run the automated validation script (requires service to be running):

```bash
cd services/hook_core
python scripts/validate_tasks.py
```

This script will:
1. Use an existing organization
2. Create tasks directly
3. Create deferred updates
4. Execute tasks
5. Verify status changes

## Seed Database with Tasks

To populate the database with sample tasks:

```bash
cd services/hook_core
python scripts/seed.py
```

This will create sample tasks with various schedules and types.

## Verification Checklist

- [ ] Can create tasks directly via API
- [ ] Tasks have correct schema (task_type, operation, recurrence, payload, schedule)
- [ ] Future modified_at creates a task and sets entity status to Pending
- [ ] /execute endpoint processes due tasks
- [ ] One-time tasks change to SUCCESS after execution
- [ ] Recurring tasks stay PENDING after execution
- [ ] Failed tasks change to ERROR status
- [ ] Entity status updates when task executes

## Troubleshooting

**Service not running**: Start with `python services/hook_core/main.py`

**Missing API key**: Check `.env` for `VALID_API_KEYS`

**No organizations**: Create one first or use seed script

**Tasks not executing**: Check that schedule is in the past using cron format
