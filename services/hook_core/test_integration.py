# """Service-level integration tests for all feature modules.
#
# Tests hit real HTTP endpoints through the FastAPI app with a live Postgres
# database (Docker).  Every module's CRUD cycle is validated end-to-end.
#
# Run:
#     PYTHONPATH=. .venv/bin/pytest services/core/test_integration.py -v
# """
#
# from __future__ import annotations
#
# import os
# import uuid
#
# # ---------------------------------------------------------------------------
# # Environment setup (must happen before ANY service import)
# # ---------------------------------------------------------------------------
# os.environ.setdefault("APP_ENV", "dev")
# os.environ.setdefault("ADMIN_USER", "test")
# os.environ.setdefault("ADMIN_PASSWORD", "test")
# os.environ.setdefault("PRIORITY_API_KEY", "x")
# os.environ.setdefault("PRIORITY_PROJECT_ID", "x")
# os.environ.setdefault("GOOGLE_BILLING_PROJECT_ID", "x")
# os.environ.setdefault("NANGO_SECRET_KEY", "x")
# os.environ.setdefault("NANGO_PUBLIC_KEY", "x")
# os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://example:example@localhost:5432/example")
# os.environ.setdefault("VALID_API_KEYS", '["test-key"]')
#
# import httpx
# import pytest
# import pytest_asyncio
# from fastapi import FastAPI, Request
# from fastapi.responses import JSONResponse
#
# from common.exceptions.models import CustomException
# from services.hook_core.router import registers_views
#
# # Use a single event loop for the entire module so that module-scoped
# # fixtures (app, client, seed) and all test methods share the same loop.
# # This is required because the DatabaseClient's asyncpg connection pool
# # is bound to the event loop that created it.
# pytestmark = pytest.mark.asyncio(loop_scope="module")
#
# # ---------------------------------------------------------------------------
# # App & client fixtures
# # ---------------------------------------------------------------------------
#
# HEADERS = {"X-Workspace-Id": "test-ws", "X-User-Id": "test-user", "X-API-KEY": "test-key"}
#
#
# @pytest_asyncio.fixture(scope="module")
# async def app():
#     """Create and configure the FastAPI app inside the test event loop."""
#     _app = FastAPI()
#     registers_views(_app)
#
#     @_app.exception_handler(CustomException)
#     async def _custom_exc_handler(_request: Request, exc: CustomException):
#         return JSONResponse(
#             status_code=exc.status_code, content={"error": str(exc), "error_code": exc.error_code or "UNKNOWN"}
#         )
#
#     return _app
#
#
# @pytest_asyncio.fixture(scope="module")
# async def client(app):
#     transport = httpx.ASGITransport(app=app)
#     async with httpx.AsyncClient(transport=transport, base_url="http://test", headers=HEADERS) as c:
#         yield c
#
#
# @pytest_asyncio.fixture(scope="module")
# async def cleanup(client):
#     """Run after all tests in the module to truncate tables."""
#     yield
#     # Truncate in reverse FK order
#     from sqlalchemy import text as sa_text
#     from sqlalchemy.ext.asyncio import create_async_engine
#
#     engine = create_async_engine(os.environ["DATABASE_URL"])
#     async with engine.begin() as conn:
#         await conn.execute(
#             sa_text(
#                 "TRUNCATE asset, license, shipment, location, storage, "
#                 "task, events, template, integration, "
#                 "supplier, product, account, site CASCADE"
#             )
#         )
#         # Also truncate history tables
#         await conn.execute(
#             sa_text(
#                 "TRUNCATE asset_history, license_history, shipment_history, "
#                 "location_history, storage_history, task_history, "
#                 "template_history, integration_history, supplier_history, "
#                 "product_history, account_history, site_history CASCADE"
#             )
#         )
#     await engine.dispose()
#
#
# # ---------------------------------------------------------------------------
# # Seed data (parent entities required by FK constraints)
# # ---------------------------------------------------------------------------
#
#
# @pytest_asyncio.fixture(scope="module")
# async def seed(client, cleanup):
#     """Create parent entities and return their IDs for child tests."""
#     data = {}
#
#     # Site
#     r = await client.post("/sites/", json={"name": "Integration Test Site"})
#     assert r.status_code == 201, r.text
#     data["site_id"] = r.json()["id"]
#
#     # Supplier
#     r = await client.post("/suppliers/", json={"name": "Integration Test Supplier"})
#     assert r.status_code == 201, r.text
#     data["supplier_id"] = r.json()["id"]
#
#     # Product
#     r = await client.post("/products/", json={"name": "Integration Test Product"})
#     assert r.status_code == 201, r.text
#     data["product_id"] = r.json()["id"]
#
#     # Account
#     r = await client.post("/accounts/", json={})
#     assert r.status_code == 201, r.text
#     data["account_id"] = r.json()["id"]
#
#     # Shipment (depends on site + supplier)
#     r = await client.post(
#         "/shipments/",
#         json={"date": "2026-01-15T10:00:00", "site_id": data["site_id"], "supplier_id": data["supplier_id"]},
#     )
#     assert r.status_code == 201, r.text
#     data["shipment_id"] = r.json()["id"]
#
#     return data
#
#
# # ===================================================================
# # Tests for each module
# # ===================================================================
#
#
# class TestAccounts:
#     async def test_crud_cycle(self, client, seed):
#         # Create
#         r = await client.post("/accounts/", json={"full_name": "Jane Doe", "email": "jane@test.com"})
#         assert r.status_code == 201
#         body = r.json()
#         account_id = body["id"]
#         assert body["full_name"] == "Jane Doe"
#
#         # List
#         r = await client.get("/accounts/")
#         assert r.status_code == 200
#         ids = [a["id"] for a in r.json()]
#         assert account_id in ids
#
#         # Get
#         r = await client.get(f"/accounts/{account_id}")
#         assert r.status_code == 200
#         assert r.json()["email"] == "jane@test.com"
#
#         # Update
#         r = await client.patch(f"/accounts/{account_id}", json={"full_name": "Jane Updated"})
#         assert r.status_code == 200
#         assert r.json()["full_name"] == "Jane Updated"
#
#         # Delete (soft)
#         r = await client.delete(f"/accounts/{account_id}")
#         assert r.status_code == 200
#
#
# class TestProducts:
#     async def test_crud_cycle(self, client, seed):
#         r = await client.post("/products/", json={"name": "Widget", "sku": "W-001"})
#         assert r.status_code == 201
#         pid = r.json()["id"]
#
#         r = await client.get("/products/")
#         assert r.status_code == 200
#
#         r = await client.get(f"/products/{pid}")
#         assert r.status_code == 200
#         assert r.json()["sku"] == "W-001"
#
#         r = await client.patch(f"/products/{pid}", json={"name": "Widget v2"})
#         assert r.status_code == 200
#         assert r.json()["name"] == "Widget v2"
#
#         r = await client.delete(f"/products/{pid}")
#         assert r.status_code == 200
#
#
# class TestSites:
#     async def test_crud_cycle(self, client, seed):
#         r = await client.post("/sites/", json={"name": "Branch Office", "city": "Tel Aviv"})
#         assert r.status_code == 201
#         sid = r.json()["id"]
#
#         r = await client.get("/sites/")
#         assert r.status_code == 200
#
#         r = await client.get(f"/sites/{sid}")
#         assert r.status_code == 200
#         assert r.json()["city"] == "Tel Aviv"
#
#         r = await client.patch(f"/sites/{sid}", json={"city": "Haifa"})
#         assert r.status_code == 200
#         assert r.json()["city"] == "Haifa"
#
#         r = await client.delete(f"/sites/{sid}")
#         assert r.status_code == 200
#
#
# class TestSuppliers:
#     async def test_crud_cycle(self, client, seed):
#         r = await client.post("/suppliers/", json={"name": "Acme Corp", "country": "US"})
#         assert r.status_code == 201
#         sid = r.json()["id"]
#
#         r = await client.get("/suppliers/")
#         assert r.status_code == 200
#
#         r = await client.get(f"/suppliers/{sid}")
#         assert r.status_code == 200
#         assert r.json()["country"] == "US"
#
#         r = await client.patch(f"/suppliers/{sid}", json={"name": "Acme Corp", "country": "UK"})
#         assert r.status_code == 200
#         assert r.json()["country"] == "UK"
#
#         r = await client.delete(f"/suppliers/{sid}")
#         assert r.status_code == 200
#
#
# class TestLocations:
#     async def test_crud_cycle(self, client, seed):
#         r = await client.post("/locations/", json={"site_id": seed["site_id"], "name": "Floor 3"})
#         assert r.status_code == 201
#         lid = r.json()["id"]
#
#         r = await client.get("/locations/")
#         assert r.status_code == 200
#
#         r = await client.get(f"/locations/{lid}")
#         assert r.status_code == 200
#         assert r.json()["name"] == "Floor 3"
#
#         r = await client.patch(f"/locations/{lid}", json={"name": "Floor 4"})
#         assert r.status_code == 200
#         assert r.json()["name"] == "Floor 4"
#
#         r = await client.delete(f"/locations/{lid}")
#         assert r.status_code == 200
#
#
# class TestStorages:
#     async def test_crud_cycle(self, client, seed):
#         r = await client.post("/storages/", json={"site_id": seed["site_id"], "name": "Warehouse A"})
#         assert r.status_code == 201
#         sid = r.json()["id"]
#
#         r = await client.get("/storages/")
#         assert r.status_code == 200
#
#         r = await client.get(f"/storages/{sid}")
#         assert r.status_code == 200
#         assert r.json()["name"] == "Warehouse A"
#
#         r = await client.patch(f"/storages/{sid}", json={"name": "Warehouse B"})
#         assert r.status_code == 200
#         assert r.json()["name"] == "Warehouse B"
#
#         r = await client.delete(f"/storages/{sid}")
#         assert r.status_code == 200
#
#
# class TestShipments:
#     async def test_crud_cycle(self, client, seed):
#         r = await client.post(
#             "/shipments/",
#             json={"date": "2026-02-01T12:00:00", "site_id": seed["site_id"], "supplier_id": seed["supplier_id"]},
#         )
#         assert r.status_code == 201
#         sid = r.json()["id"]
#
#         r = await client.get("/shipments/")
#         assert r.status_code == 200
#
#         r = await client.get(f"/shipments/{sid}")
#         assert r.status_code == 200
#
#         r = await client.patch(f"/shipments/{sid}", json={"notes": "Updated"})
#         assert r.status_code == 200
#         assert r.json()["notes"] == "Updated"
#
#         r = await client.delete(f"/shipments/{sid}")
#         assert r.status_code == 200
#
#
# class TestLicenses:
#     async def test_crud_cycle(self, client, seed):
#         r = await client.post("/licenses/", json={"product_id": seed["product_id"]})
#         assert r.status_code == 201
#         lid = r.json()["id"]
#
#         r = await client.get("/licenses/")
#         assert r.status_code == 200
#
#         r = await client.get(f"/licenses/{lid}")
#         assert r.status_code == 200
#
#         r = await client.patch(f"/licenses/{lid}", json={"tags": ["important"]})
#         assert r.status_code == 200
#
#         r = await client.delete(f"/licenses/{lid}")
#         assert r.status_code == 200
#
#
# class TestAssets:
#     async def test_crud_cycle(self, client, seed):
#         r = await client.post(
#             "/assets/",
#             json={
#                 "product_id": seed["product_id"],
#                 "supplier_id": seed["supplier_id"],
#                 "shipment_id": seed["shipment_id"],
#                 "serial": "SN-001",
#             },
#         )
#         assert r.status_code == 201
#         aid = r.json()["id"]
#
#         r = await client.get("/assets/")
#         assert r.status_code == 200
#
#         r = await client.get(f"/assets/{aid}")
#         assert r.status_code == 200
#         assert r.json()["serial"] == "SN-001"
#
#         r = await client.patch(f"/assets/{aid}", json={"serial": "SN-002"})
#         assert r.status_code == 200
#         assert r.json()["serial"] == "SN-002"
#
#         r = await client.delete(f"/assets/{aid}")
#         assert r.status_code == 200
#
#
# class TestIntegrations:
#     async def test_crud_cycle(self, client, seed):
#         r = await client.post("/integrations/", json={"provider_id": "test-provider"})
#         assert r.status_code == 201
#         iid = r.json()["id"]
#
#         r = await client.get("/integrations/")
#         assert r.status_code == 200
#
#         r = await client.get(f"/integrations/{iid}")
#         assert r.status_code == 200
#         assert r.json()["provider_id"] == "test-provider"
#
#         r = await client.patch(f"/integrations/{iid}", json={"connection_id": "conn-1"})
#         assert r.status_code == 200
#
#         r = await client.delete(f"/integrations/{iid}")
#         assert r.status_code == 200
#
#
# class TestEvents:
#     """Events are immutable (create + read only, no update/delete)."""
#
#     async def test_create_and_read(self, client, seed):
#         r = await client.post("/events/", json={"name": "test-event", "entity_type": "product"})
#         assert r.status_code == 201
#         eid = r.json()["id"]
#
#         r = await client.get("/events/")
#         assert r.status_code == 200
#
#         r = await client.get(f"/events/{eid}")
#         assert r.status_code == 200
#         assert r.json()["name"] == "test-event"
#
#
# class TestTasks:
#     async def test_crud_cycle(self, client, seed):
#         entity_id = str(uuid.uuid4())
#         r = await client.post(
#             "/tasks/", json={"entity_id": entity_id, "entity_type": "product",
#             "task_metadata": {"action": "provision"}}
#         )
#         assert r.status_code == 201
#         tid = r.json()["id"]
#
#         r = await client.get("/tasks/")
#         assert r.status_code == 200
#
#         r = await client.get(f"/tasks/{tid}")
#         assert r.status_code == 200
#
#         r = await client.patch(f"/tasks/{tid}", json={"status": "SUCCESS"})
#         assert r.status_code == 200
#
#         r = await client.delete(f"/tasks/{tid}")
#         assert r.status_code == 200
#
#
# class TestTemplates:
#     async def test_crud_cycle(self, client, seed):
#         r = await client.post("/templates/", json={"name": "Onboarding v1"})
#         assert r.status_code == 201
#         tid = r.json()["id"]
#
#         r = await client.get("/templates/")
#         assert r.status_code == 200
#
#         r = await client.get(f"/templates/{tid}")
#         assert r.status_code == 200
#         assert r.json()["name"] == "Onboarding v1"
#
#         r = await client.patch(f"/templates/{tid}", json={"name": "Onboarding v2"})
#         assert r.status_code == 200
#         assert r.json()["name"] == "Onboarding v2"
#
#         r = await client.delete(f"/templates/{tid}")
#         assert r.status_code == 200
#
#
# # ---------------------------------------------------------------------------
# # Additional fixtures for expanded test coverage
# # ---------------------------------------------------------------------------
#
#
# @pytest_asyncio.fixture(scope="module")
# async def db_engine():
#     """Direct SQLAlchemy async engine for querying history tables."""
#     from sqlalchemy.ext.asyncio import create_async_engine
#
#     engine = create_async_engine(os.environ["DATABASE_URL"])
#     yield engine
#     await engine.dispose()
#
#
# @pytest_asyncio.fixture(scope="module")
# async def other_ws_client(app):
#     """HTTP client that sends requests under a different workspace."""
#     other_headers = {**HEADERS, "X-Workspace-Id": "other-ws"}
#     transport = httpx.ASGITransport(app=app)
#     async with httpx.AsyncClient(transport=transport, base_url="http://test", headers=other_headers) as c:
#         yield c
#
#
# # ===================================================================
# # History verification tests
# # ===================================================================
#
#
# class TestHistory:
#     async def test_create_adds_insert_history(self, client, seed, db_engine):
#         """Creating an account writes an INSERT row to account_history."""
#         from sqlalchemy import text as sa_text
#
#         r = await client.post("/accounts/", json={"full_name": "History User", "email": "hist@test.com"})
#         assert r.status_code == 201
#         account_id = r.json()["id"]
#
#         async with db_engine.begin() as conn:
#             result = await conn.execute(
#                 sa_text("SELECT * FROM account_history WHERE id = :id ORDER BY version"), {"id": account_id}
#             )
#             rows = result.mappings().all()
#
#         assert len(rows) == 1
#         assert rows[0]["change_type"] == "INSERT"
#         assert rows[0]["version"] == 1
#         assert str(rows[0]["id"]) == account_id
#
#     async def test_update_adds_update_history(self, client, seed, db_engine):
#         """Updating an account appends an UPDATE row with the NEW (post-update) state."""
#         from sqlalchemy import text as sa_text
#
#         r = await client.post("/accounts/", json={"full_name": "Before Update"})
#         assert r.status_code == 201
#         account_id = r.json()["id"]
#
#         r = await client.patch(f"/accounts/{account_id}", json={"full_name": "After Update"})
#         assert r.status_code == 200
#
#         async with db_engine.begin() as conn:
#             result = await conn.execute(
#                 sa_text("SELECT * FROM account_history WHERE id = :id ORDER BY version"), {"id": account_id}
#             )
#             rows = result.mappings().all()
#
#         assert len(rows) == 2
#         insert_row = rows[0]
#         update_row = rows[1]
#         assert insert_row["change_type"] == "INSERT"
#         assert update_row["change_type"] == "UPDATE"
#         # UPDATE row must contain the post-update value, not the original
#         assert update_row["full_name"] == "After Update"
#
#     async def test_delete_adds_update_history_with_archived_status(self, client, seed, db_engine):
#         """Soft-deleting an account writes an UPDATE row with status='Archived'."""
#         from sqlalchemy import text as sa_text
#
#         r = await client.post("/accounts/", json={"full_name": "To Be Deleted"})
#         assert r.status_code == 201
#         account_id = r.json()["id"]
#
#         r = await client.delete(f"/accounts/{account_id}")
#         assert r.status_code == 200
#
#         async with db_engine.begin() as conn:
#             result = await conn.execute(
#                 sa_text("SELECT * FROM account_history WHERE id = :id ORDER BY version"), {"id": account_id}
#             )
#             rows = result.mappings().all()
#
#         assert len(rows) == 2
#         assert rows[0]["change_type"] == "INSERT"
#         assert rows[1]["change_type"] == "UPDATE"
#         # Soft-delete sets status to 'Archived'; the UPDATE row must reflect the new state
#         assert rows[1]["status"] == "Archived"
#
#     async def test_history_version_increments(self, client, seed, db_engine):
#         """Each write to an account increments the history version: 1 → 2 → 3."""
#         from sqlalchemy import text as sa_text
#
#         r = await client.post("/accounts/", json={"full_name": "Version Test"})
#         assert r.status_code == 201
#         account_id = r.json()["id"]
#
#         r = await client.patch(f"/accounts/{account_id}", json={"full_name": "Version Test v2"})
#         assert r.status_code == 200
#
#         r = await client.delete(f"/accounts/{account_id}")
#         assert r.status_code == 200
#
#         async with db_engine.begin() as conn:
#             result = await conn.execute(
#                 sa_text("SELECT version, change_type FROM account_history WHERE id = :id ORDER BY version"),
#                 {"id": account_id},
#             )
#             rows = result.mappings().all()
#
#         assert len(rows) == 3
#         assert rows[0]["version"] == 1
#         assert rows[1]["version"] == 2
#         assert rows[2]["version"] == 3
#         assert rows[0]["change_type"] == "INSERT"
#         assert rows[1]["change_type"] == "UPDATE"
#         assert rows[2]["change_type"] == "UPDATE"
#
#
# # ===================================================================
# # Soft-delete visibility tests
# # ===================================================================
#
#
# class TestSoftDelete:
#     async def test_deleted_record_not_in_list(self, client, seed):
#         """A soft-deleted account must not appear in the list endpoint."""
#         r = await client.post("/accounts/", json={"full_name": "Soft Delete List Test"})
#         assert r.status_code == 201
#         account_id = r.json()["id"]
#
#         r = await client.delete(f"/accounts/{account_id}")
#         assert r.status_code == 200
#
#         r = await client.get("/accounts/")
#         assert r.status_code == 200
#         ids_in_list = [a["id"] for a in r.json()]
#         assert account_id not in ids_in_list
#
#     async def test_deleted_record_returns_404(self, client, seed):
#         """A soft-deleted account fetched by ID must return 404."""
#         r = await client.post("/accounts/", json={"full_name": "Soft Delete Get Test"})
#         assert r.status_code == 201
#         account_id = r.json()["id"]
#
#         r = await client.delete(f"/accounts/{account_id}")
#         assert r.status_code == 200
#
#         r = await client.get(f"/accounts/{account_id}")
#         assert r.status_code == 404
#
#
# # ===================================================================
# # Error handling — 404 on non-existent records
# # ===================================================================
#
#
# class TestErrorHandling:
#     async def test_get_nonexistent_returns_404(self, client, seed):
#         """GET on a random UUID that does not exist must return 404."""
#         random_id = str(uuid.uuid4())
#         r = await client.get(f"/accounts/{random_id}")
#         assert r.status_code == 404
#
#     async def test_update_nonexistent_returns_404(self, client, seed):
#         """PATCH on a random UUID that does not exist must return 404."""
#         random_id = str(uuid.uuid4())
#         r = await client.patch(f"/accounts/{random_id}", json={"full_name": "Ghost"})
#         assert r.status_code == 404
#
#     async def test_delete_nonexistent_returns_404(self, client, seed):
#         """DELETE on a random UUID that does not exist must return 404."""
#         random_id = str(uuid.uuid4())
#         r = await client.delete(f"/accounts/{random_id}")
#         assert r.status_code == 404
#
#
# # ===================================================================
# # Workspace isolation tests
# # ===================================================================
#
#
# class TestWorkspaceIsolation:
#     async def test_records_isolated_by_workspace(self, client, other_ws_client, seed):
#         """A site created in 'test-ws' must not appear when listing from 'other-ws'."""
#         r = await client.post("/sites/", json={"name": "WS Isolation Site"})
#         assert r.status_code == 201
#         site_id = r.json()["id"]
#
#         r = await other_ws_client.get("/sites/")
#         assert r.status_code == 200
#         ids_in_other_ws = [s["id"] for s in r.json()]
#         assert site_id not in ids_in_other_ws
#
#     async def test_get_from_other_workspace_returns_404(self, client, other_ws_client, seed):
#         """GET on a site that belongs to 'test-ws' must return 404 when called from 'other-ws'."""
#         r = await client.post("/sites/", json={"name": "WS Isolation Get Site"})
#         assert r.status_code == 201
#         site_id = r.json()["id"]
#
#         r = await other_ws_client.get(f"/sites/{site_id}")
#         assert r.status_code == 404
#
#
# # ===================================================================
# # Bulk operations tests
# # ===================================================================
#
#
# class TestBulkOperations:
#     async def test_bulk_create_accounts(self, client, seed):
#         """POST /accounts/bulk with a list of two items must return 201 and two records."""
#         payload = [
#             {"full_name": "Bulk User One", "email": "bulk1@test.com"},
#             {"full_name": "Bulk User Two", "email": "bulk2@test.com"},
#         ]
#         r = await client.post("/accounts/bulk", json=payload)
#         assert r.status_code == 201
#         body = r.json()
#         assert isinstance(body, list)
#         assert len(body) == 2
#         names = {item["full_name"] for item in body}
#         assert names == {"Bulk User One", "Bulk User Two"}
#
#     async def test_bulk_delete_accounts(self, client, seed):
#         """DELETE /accounts/bulk with a list of two IDs must return 200 and two archived records."""
#         # Create two accounts to delete
#         r1 = await client.post("/accounts/", json={"full_name": "Bulk Delete One"})
#         assert r1.status_code == 201
#         id1 = r1.json()["id"]
#
#         r2 = await client.post("/accounts/", json={"full_name": "Bulk Delete Two"})
#         assert r2.status_code == 201
#         id2 = r2.json()["id"]
#
#         import json as _json
#
#         r = await client.request(
#             "DELETE", "/accounts/bulk", content=_json.dumps([id1, id2]), headers={"Content-Type": "application/json"}
#         )
#         assert r.status_code == 200, r.text
#         body = r.json()
#         assert isinstance(body, list)
#         assert len(body) == 2
#         deleted_ids = {item["id"] for item in body}
#         assert deleted_ids == {id1, id2}
#
#
# # ===================================================================
# # Pagination tests
# # ===================================================================
#
#
# class TestPagination:
#     async def test_list_with_limit(self, client, seed):
#         """GET /products/?limit=2 must return at most 2 items."""
#         # Create 3 products to ensure there are enough records
#         for i in range(3):
#             r = await client.post("/products/", json={"name": f"Pagination Product {i}"})
#             assert r.status_code == 201
#
#         r = await client.get("/products/", params={"limit": 2, "offset": 0})
#         assert r.status_code == 200
#         assert len(r.json()) <= 2
#
#     async def test_list_with_offset(self, client, seed):
#         """GET /products/?limit=100 with different offsets must return different slices."""
#         # Create 3 known products for a stable reference
#         created_ids = []
#         for i in range(3):
#             r = await client.post("/products/", json={"name": f"Offset Product {i}"})
#             assert r.status_code == 201
#             created_ids.append(r.json()["id"])
#
#         r_zero = await client.get("/products/", params={"limit": 100, "offset": 0})
#         assert r_zero.status_code == 200
#         ids_at_zero = [p["id"] for p in r_zero.json()]
#
#         r_one = await client.get("/products/", params={"limit": 100, "offset": 1})
#         assert r_one.status_code == 200
#         ids_at_one = [p["id"] for p in r_one.json()]
#
#         # With offset=1 the first record at offset=0 must be absent
#         assert len(ids_at_zero) > len(ids_at_one)
#         assert ids_at_zero[0] not in ids_at_one
