# Entity API Normalization Plan

## Goal

Reduce entity endpoints from **12 to 7 per entity** by consolidating single/bulk operations and normalizing history routes. All operations accept bulk input (arrays) by default. No `/{entity_id}` path params for CRUD — everything goes through the root with optional ID filtering.

## Final Endpoint Structure

For each entity (e.g., `/entities/accounts`):

```
GET    /                    → Get entities (optional ids filter + pagination)
POST   /                    → Create entities (array body)
PATCH  /                    → Update entities (array body)
DELETE /                    → Delete entities (array body)
GET    /history             → History records (optional entity_ids filter + pagination)
GET    /history/changelog   → Human-readable changelogs (optional entity_ids filter + pagination)
GET    /history/diff        → Field-level diffs (optional entity_ids filter + pagination)
```

**Total: 7 endpoints × ~12 entities = ~84** (down from 144)

## Endpoints Removed

| Removed Endpoint | Replaced By |
|---|---|
| `GET /` (list all) | `GET /` with no `ids` param (same path, new semantics) |
| `GET /{entity_id}` | `GET /?ids={entity_id}` |
| `POST /` (single create) | `POST /` with single-item array body |
| `PATCH /{entity_id}` | `PATCH /` with single-item array body |
| `DELETE /{entity_id}` | `DELETE /` with single-item array body |
| `POST /bulk` | `POST /` (was `/bulk`, now root) |
| `PATCH /bulk` | `PATCH /` (was `/bulk`, now root) |
| `DELETE /bulk` | `DELETE /` (was `/bulk`, now root) |
| `GET /history` (org-wide) | `GET /history` with no `entity_ids` param (same path) |
| `GET /history/{entity_id}` | `GET /history?entity_ids={id}` |
| `GET /history/summary/{entity_id}` | `GET /history/changelog?entity_ids={id}` |
| `GET /history/diff/{entity_id}` | `GET /history/diff?entity_ids={id}` |

## Detailed Implementation Steps

### Step 1: Update `DatabaseClient` — add bulk-get and bulk-history methods

**File:** `common/async_sqlalchemy_client/client.py`

**1a. Add `get_many` method** (new, after existing `get` method ~line 79):

```python
async def get_many(
    self, model: type[Base], record_ids: list[uuid.UUID], organization_id: str
) -> list[Base]:
    """Retrieve multiple records by primary key."""
    async with self.session(organization_id) as db_session:
        stmt = select(model).where(model.id.in_(record_ids))
        result = await db_session.execute(stmt)
        return list(result.scalars().all())
```

**1b. Add `entity_ids` filter to `list_history`** — change signature to accept optional `entity_ids`:

```python
async def list_history(
    self,
    model: type[Base],
    organization_id: str,
    limit: int = 100,
    offset: int = 0,
    *,
    entity_ids: list[uuid.UUID] | None = None,
) -> list[Base]:
    """List history records with optional entity ID filtering."""
    async with self.session(organization_id) as db_session:
        stmt = select(model).order_by(model.changed_at.desc())
        if entity_ids:
            stmt = stmt.where(model.id.in_(entity_ids))
        stmt = stmt.limit(limit).offset(offset)
        result = await db_session.execute(stmt)
        return list(result.scalars().all())
```

**1c. Update `get_entity_history`** — rename to `get_entities_history`, accept list of IDs:

```python
async def get_entities_history(
    self,
    model: type[Base],
    entity_ids: list[uuid.UUID],
    organization_id: str,
    limit: int = 100,
    offset: int = 0,
    *,
    ascending: bool = False,
) -> list[Base]:
    """List history records for specific entities."""
    async with self.session(organization_id) as db_session:
        order = model.version.asc() if ascending else model.version.desc()
        stmt = (
            select(model)
            .where(model.id.in_(entity_ids))
            .order_by(order)
            .limit(limit)
            .offset(offset)
        )
        result = await db_session.execute(stmt)
        return list(result.scalars().all())
```

> **Note:** Remove the old single-entity `get_entity_history` method entirely.

---

### Step 2: Update `AbstractEntityHandler` — consolidate handler methods

**File:** `common/core_entity/handler.py`

**2a. Replace `list` + `get` with a unified `get` method:**

```python
async def get(
    self, organization_id: str, *, ids: list[uuid.UUID] | None = None, limit: int = 100, offset: int = 0
) -> list:
    """Return entities — all (paginated) or filtered by IDs."""
    if ids:
        records = await self.db_client.get_many(self.entity_model, ids, organization_id)
    else:
        records = await self.db_client.list(self.entity_model, organization_id, limit=limit, offset=offset)
    return [self.response_model.model_validate(r) for r in records]
```

Remove the old `list` method entirely.

**2b. Replace `create` + `bulk_create` with unified `create`:**

Rename current `bulk_create` to `create`. Remove the old single `create` method.

The new `create` is the existing `bulk_create` — it always accepts a list. The handler already handles deferred processing for arrays, so single items are just arrays of length 1.

```python
async def create(self, items: list, organization_id: str, created_by: str) -> list:
    """Create one or more entities."""
    immediate_items, deferred_metadata = await self._deferred_handler.process_bulk_create(
        items, self._active_status
    )
    records = await self.db_client.bulk_create(self.entity_model, immediate_items, organization_id, created_by)
    await self._deferred_handler.schedule_bulk_create_tasks(
        records, deferred_metadata, self._active_status, organization_id, created_by
    )
    return [self.response_model.model_validate(r) for r in records]
```

**2c. Replace `update` + `bulk_update` with unified `update`:**

Rename current `bulk_update` to `update`. Remove the old single `update` method.

**2d. Replace `delete` + `bulk_delete` with unified `delete`:**

Rename current `bulk_delete` to `delete`. Remove the old single `delete` method.

**2e. Consolidate history methods:**

Replace `list_history` + `get_entity_history` with:

```python
async def get_history(
    self, organization_id: str, *, entity_ids: list[uuid.UUID] | None = None, limit: int = 100, offset: int = 0
) -> list:
    """Return history records — all (paginated) or filtered by entity IDs."""
    return await self.db_client.list_history(
        self.history_model, organization_id, limit=limit, offset=offset, entity_ids=entity_ids
    )
```

Replace `get_history_summary` with `get_changelog` — accept list of entity IDs:

```python
async def get_changelog(
    self, entity_ids: list[uuid.UUID], organization_id: str, *, limit: int = 100, offset: int = 0
) -> list[VersionSummaryResponse]:
    """Return human-readable changelogs for given entities."""
    records = await self.db_client.get_entities_history(
        self.history_model, entity_ids, organization_id, limit=limit, offset=offset, ascending=True
    )
    summaries = self._changelog_engine.run(records)
    return [
        VersionSummaryResponse(
            version=s.version, changed_at=s.changed_at, change_type=s.change_type,
            modified_by=s.modified_by, summary=s.summary,
        )
        for s in summaries
    ]
```

Replace `get_history_diff` with `get_diff` — accept list of entity IDs:

```python
async def get_diff(
    self, entity_ids: list[uuid.UUID], organization_id: str, *, limit: int = 100, offset: int = 0
) -> list[VersionDiffResponse]:
    """Return field-level diffs for given entities."""
    records = await self.db_client.get_entities_history(
        self.history_model, entity_ids, organization_id, limit=limit, offset=offset, ascending=True
    )
    diffs = self._changelog_engine.run_diff(records)
    return [
        VersionDiffResponse(
            version=d.version, changed_at=d.changed_at, change_type=d.change_type,
            modified_by=d.modified_by,
            diffs=[
                FieldDiffResponse(field=fd.field, old_value=fd.old_value, new_value=fd.new_value,
                                  label=fd.meta.label, field_type=fd.meta.field_type.value)
                for fd in d.diffs
            ],
        )
        for d in diffs
    ]
```

---

### Step 3: Update `AbstractEntityRouter` — rewrite route registration

**File:** `common/core_entity/router.py`

Replace the entire `_register_routes` and all sub-methods with:

```python
def _register_routes(self) -> None:
    self._register_get_route()
    self._register_create_route()
    self._register_update_route()
    self._register_delete_route()
    self._register_history_routes()
```

**3a. `_register_get_route`** — GET / with optional `ids` query param:

```python
def _register_get_route(self) -> None:
    get_handler = self.get_handler

    @self.router.get("/")
    async def get_entities(
        request: Request,
        ids: list[uuid.UUID] | None = Query(default=None),
        limit: int = Query(100, ge=1, le=1000),
        offset: int = Query(0, ge=0),
    ):
        organization_id = request.state.auth.organization_id
        return await get_handler().get(organization_id, ids=ids, limit=limit, offset=offset)
```

**3b. `_register_create_route`** — POST / always array body:

```python
def _register_create_route(self) -> None:
    get_handler = self.get_handler
    CreateModel = self.create_model

    @self.router.post("/", status_code=201)
    async def create_entities(request: Request, body: list[CreateModel]):
        organization_id = request.state.auth.organization_id
        created_by = request.state.auth.user_id
        return await get_handler().create(body, organization_id, created_by)
```

**3c. `_register_update_route`** — PATCH / always array body:

```python
def _register_update_route(self) -> None:
    get_handler = self.get_handler
    UpdateModel = self.update_model

    @self.router.patch("/")
    async def update_entities(request: Request, body: list[UpdateModel]):
        organization_id = request.state.auth.organization_id
        modified_by = request.state.auth.user_id
        return await get_handler().update(body, organization_id, modified_by)
```

**3d. `_register_delete_route`** — DELETE / always array body:

```python
def _register_delete_route(self) -> None:
    get_handler = self.get_handler

    @self.router.delete("/")
    async def delete_entities(
        request: Request,
        body: list[uuid.UUID],
        modified_at: datetime | None = Query(default=None),
    ):
        organization_id = request.state.auth.organization_id
        modified_by = request.state.auth.user_id
        return await get_handler().delete(body, organization_id, modified_by, modified_at=modified_at)
```

**3e. `_register_history_routes`** — 3 history endpoints:

```python
def _register_history_routes(self) -> None:
    get_handler = self.get_handler

    @self.router.get("/history")
    async def get_history(
        request: Request,
        entity_ids: list[uuid.UUID] | None = Query(default=None),
        limit: int = Query(100, ge=1, le=1000),
        offset: int = Query(0, ge=0),
    ):
        organization_id = request.state.auth.organization_id
        return await get_handler().get_history(
            organization_id, entity_ids=entity_ids, limit=limit, offset=offset
        )

    @self.router.get("/history/changelog")
    async def get_changelog(
        request: Request,
        entity_ids: list[uuid.UUID] = Query(...),
        limit: int = Query(100, ge=1, le=1000),
        offset: int = Query(0, ge=0),
    ):
        organization_id = request.state.auth.organization_id
        return await get_handler().get_changelog(entity_ids, organization_id, limit=limit, offset=offset)

    @self.router.get("/history/diff")
    async def get_diff(
        request: Request,
        entity_ids: list[uuid.UUID] = Query(...),
        limit: int = Query(100, ge=1, le=1000),
        offset: int = Query(0, ge=0),
    ):
        organization_id = request.state.auth.organization_id
        return await get_handler().get_diff(entity_ids, organization_id, limit=limit, offset=offset)
```

> **Note:** `changelog` and `diff` require `entity_ids` (non-optional) since generating changelogs org-wide is expensive and not useful. `history` keeps it optional for org-wide browsing.

**3f. Remove methods that are no longer needed:**
- `_register_list_route`
- `_register_bulk_routes`
- `_register_bulk_create_route`
- `_register_bulk_update_route`
- `_register_bulk_delete_route`

**3g. Remove class attributes that are no longer needed:**

The `history_response_model` class attribute on `AbstractEntityRouter` can be removed — history response types are now handled internally by the handler (returning `VersionSummaryResponse` / `VersionDiffResponse`).

---

### Step 4: Update `LicenseHandler` override

**File:** `services/hook_core/entities/licenses/handler.py`

`LicenseHandler` overrides `bulk_delete`. Since `bulk_delete` is being renamed to `delete`, update the override to match the new method name.

---

### Step 5: Update entity router subclasses — remove `history_response_model`

**Files:** All 12 entity `router.py` files under `services/hook_core/entities/*/router.py`

Each subclass defines `history_response_model = ...`. Remove this attribute since it's no longer needed on the router.

No other changes needed in subclasses — they only override `create_handler`, which is unchanged.

---

### Step 6: Update `common/core_entity/test_handler.py`

**File:** `common/core_entity/test_handler.py`

Update test cases to match the new method signatures:
- `handler.list(...)` → `handler.get(org_id)` (no ids = list all)
- `handler.get(entity_id, org_id)` → `handler.get(org_id, ids=[entity_id])`
- `handler.create(body, ...)` → `handler.create([body], ...)`
- `handler.update(entity_id, body, ...)` → `handler.update([body], ...)`
- `handler.delete(entity_id, ...)` → `handler.delete([entity_id], ...)`
- `handler.list_history(...)` → `handler.get_history(org_id)`
- `handler.get_entity_history(id, ...)` → `handler.get_history(org_id, entity_ids=[id])`
- `handler.get_history_summary(id, ...)` → `handler.get_changelog([id], org_id)`
- `handler.get_history_diff(id, ...)` → `handler.get_diff([id], org_id)`

---

### Step 7: Cleanup `__init__.py` exports

**File:** `common/core_entity/__init__.py`

No changes needed — still exports `AbstractEntityHandler` and `AbstractEntityRouter`.

---

## Execution Order

1. **DatabaseClient** (Step 1) — no dependents break, only adds new methods
2. **AbstractEntityHandler** (Step 2) — depends on Step 1
3. **AbstractEntityRouter** (Step 3) — depends on Step 2
4. **LicenseHandler** (Step 4) — depends on Step 2
5. **Entity router subclasses** (Step 5) — depends on Step 3
6. **Tests** (Step 6) — depends on Steps 2-3

Steps 4 and 5 can be done in parallel. All steps are within `common/` and `services/hook_core/entities/` only.

## Files Changed Summary

| File | Change Type |
|---|---|
| `common/async_sqlalchemy_client/client.py` | Modify (add `get_many`, update `list_history`, rename `get_entity_history` → `get_entities_history`) |
| `common/core_entity/handler.py` | Rewrite (consolidate 10 methods → 6) |
| `common/core_entity/router.py` | Rewrite (consolidate 12 → 7 endpoints, remove 6 registration methods) |
| `common/core_entity/test_handler.py` | Update test calls to match new signatures |
| `services/hook_core/entities/licenses/handler.py` | Rename `bulk_delete` → `delete` |
| `services/hook_core/entities/*/router.py` (12 files) | Remove `history_response_model` attribute |
