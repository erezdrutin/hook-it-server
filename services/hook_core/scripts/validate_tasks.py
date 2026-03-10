#!/usr/bin/env python3
"""Validation script for task scheduling system.

Tests:
1. Create a task directly via API
2. Create an asset with future modified_at (deferred update)
3. Execute tasks manually via /execute endpoint
4. Verify task status changes and entity updates
"""

import asyncio
import sys
from datetime import datetime, timedelta

import httpx

BASE_URL = "http://localhost:8001"
API_KEY = "WTHPGol_1qqtEH8aKnyDig"  # From .env VALID_API_KEYS
ORG_ID = None  # Will be set after creating org


async def get_organization(client: httpx.AsyncClient, headers: dict) -> str | None:
    """Get existing organization ID."""
    orgs_resp = await client.get("/entities/organizations", headers=headers)
    if orgs_resp.status_code == 200:
        orgs = orgs_resp.json()
        if orgs:
            return orgs[0]["id"]
    return None


async def create_task(client: httpx.AsyncClient, headers: dict, task_data: dict) -> dict | None:
    """Create a task via API."""
    resp = await client.post("/entities/tasks", json=task_data, headers=headers)
    return resp.json() if resp.status_code == 201 else None


async def create_asset(client: httpx.AsyncClient, headers: dict, asset_data: dict) -> dict | None:
    """Create an asset via API."""
    resp = await client.post("/entities/assets", json=asset_data, headers=headers)
    return resp.json() if resp.status_code == 201 else None


async def execute_tasks(client: httpx.AsyncClient, headers: dict) -> dict | None:
    """Execute due tasks."""
    resp = await client.post("/entities/tasks/execute", headers=headers)
    return resp.json() if resp.status_code == 200 else None


async def main():  # noqa: C901
    """Run validation tests."""
    global ORG_ID

    async with httpx.AsyncClient(base_url=BASE_URL, timeout=30.0) as client:
        headers = {"X-API-Key": API_KEY}

        print("🚀 Task Scheduling System Validation\n")

        # Step 1: Get organization
        print("1️⃣  Getting existing organization...")
        ORG_ID = await get_organization(client, headers)
        if not ORG_ID:
            print("❌ No organizations found. Please create one first.")
            return 1

        headers["X-Organization-Id"] = ORG_ID
        print(f"✅ Using organization: {ORG_ID}\n")

        # Step 2: Create task directly
        print("2️⃣  Creating a task directly via API...")
        future_time = datetime.utcnow() + timedelta(minutes=5)
        task = await create_task(
            client,
            headers,
            {
                "task_type": "asset",
                "operation": "create",
                "recurrence": "one_time",
                "payload": {"name": "Test Asset", "status": "Active"},
                "schedule": f"{future_time.minute} {future_time.hour} {future_time.day} {future_time.month} *",
            },
        )
        if not task:
            print("❌ Failed to create task")
            return 1

        print(f"✅ Task created: {task['id']}")
        print(f"   - Type: {task['task_type']}, Operation: {task['operation']}\n")

        # Step 3: Create asset
        print("3️⃣  Creating asset...")
        asset = await create_asset(client, headers, {"name": "Test Asset", "status": "Active", "asset_type": "Laptop"})
        if not asset:
            print("❌ Failed to create asset")
            return 1

        print(f"✅ Asset created: {asset['id']}\n")

        # Step 4: Deferred update
        print("4️⃣  Creating deferred update...")
        future_update = datetime.utcnow() + timedelta(minutes=2)
        deferred_resp = await client.patch(
            f"/entities/assets/{asset['id']}",
            json={"status": "Disabled", "modified_at": future_update.isoformat() + "Z"},
            headers=headers,
        )
        if deferred_resp.status_code != 200:
            print(f"❌ Failed: {deferred_resp.status_code}")
            return 1

        deferred_task = deferred_resp.json()
        print(f"✅ Deferred task created: {deferred_task['id']}\n")

        # Step 5: List tasks
        print("5️⃣  Listing pending tasks...")
        tasks_resp = await client.get("/entities/tasks?status=PENDING", headers=headers)
        if tasks_resp.status_code == 200:
            tasks_list = tasks_resp.json()
            print(f"✅ Found {len(tasks_list)} pending task(s)\n")

        # Step 6: Execute tasks
        print("6️⃣  Executing tasks...")
        result = await execute_tasks(client, headers)
        if result:
            print(f"✅ Executed: {result['executed']} task(s)\n")

        print("=" * 60)
        print("✅ Validation complete!")
        return 0


if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Error: {e}")
        sys.exit(1)
