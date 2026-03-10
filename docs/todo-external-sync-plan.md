# External Sync — Inventory & Users Redesign

## Rating of Current Implementation: 3/10

### What Works
- `BaseAggregator` pattern (parallel fetch + merge) is solid in concept.
- `_gather` correctly handles exceptions per-provider without failing the whole batch.
- Priority ordering for dedup is a valid approach.

### What's Broken
| Problem | Where | Impact |
|---|---|---|
| **Credentials passed in request body** | `InventoryCredentials`, `UsersCredentials` | Callers must know and pass each provider's API keys/secrets. Defeats the purpose of having an `integration` entity in DB that stores `provider_id`, `connection_id`, and `metadata`. |
| **No workspace context** | Both aggregators | No `organization_id` — can't read integration config from DB, can't scope results to a tenant. |
| **POST `/inventory/sync`** returns data instead of persisting | `inventory/router.py` | Named "sync" but behaves as a read. No DB write. Inventory is supposed to be persisted offline. |
| **POST `/users`** is a POST that reads data | `users/router.py` | Violates REST — POST implies creation. This is a cached read masquerading as a write. |
| **Response-level caching (`@cache`)** | Both routers | Caches serialized HTTP response for 5 min. Not tenant-aware, not invalidatable, hides stale data. |
| **`InventoryCredentials` model is integration-specific** | `inventory/models.py` | Each new provider requires a new nested credential model + aggregator wiring. Not extensible. |
| **Merge logic ignores serials for dedup** | `InventoryAggregator.merge` | Assets just get appended (`all_assets.extend`), no serial-based dedup. Products dedup by ID but assets don't. |
| **Users merge loses non-email data** | `UsersAggregator.merge` | Overwrites entire user by email. No field-level merge or source tracking beyond the final winner. |
| **No normalized response from integration providers** | Integration routers vs aggregator | Jamf returns `AssetsResponse`, Priority returns `list[PriorityCustomerSerial]` — different shapes. The aggregator can't consume Priority data without a custom adapter. |
| **URL structure doesn't match REST or repo conventions** | `/inventory/sync`, `/users` | Doesn't sit under `/integrations` or `/entities`. Orphaned top-level routes. |

---

## Proposed Architecture

### Core Insight

Now that integrations are DB entities with `provider_id`, `connection_id`, and `metadata` (JSONB) per `organization_id`, the aggregators **don't need credentials passed in** — they can read them from the DB. The flow becomes:

```
Request (org_id from middleware) → Read integrations from DB → Build provider calls → Fetch → Merge → Return/Persist
```

### Two Distinct Features

These share the same "fetch from external providers" step but diverge in persistence and security:

| Feature | Inventory Sync | User Sync |
|---|---|---|
| **Purpose** | Import assets, products, suppliers, shipments, sites into DB | Fetch external user directory + persist minimal reference records (`source`, `source_id`, `email`) in `account` table |
| **Persistence** | Full entity upsert (all fields) | **Partial** — only `source`, `source_id`, `email` persisted in `account`. Full profile (name, phone, dept, image) returned live from providers but never stored. |
| **Trigger** | Manual or scheduled POST | GET for live view, POST for sync to DB |
| **Latency tolerance** | High (can be async/background) | GET: low (user-facing). POST sync: medium. |
| **Data volume** | Large (full inventory) | Medium (user list) |
| **Why persist partial?** | N/A | Enables FK references from assets/tasks even when external API is down. Over time builds a stable account registry. |

### Module Structure (Vertical Slice)

```
services/hook_core/external/
├── __init__.py
├── common/
│   ├── __init__.py
│   ├── aggregator.py        # BaseExternalAggregator (replaces BaseAggregator)
│   ├── models.py            # Shared normalized provider response models
│   └── resolver.py          # IntegrationResolver: reads DB integrations → builds provider map
├── inventory/
│   ├── __init__.py
│   ├── router.py            # GET /external/inventory, POST /external/inventory/sync
│   ├── handler.py           # InventorySyncHandler (fetch + merge + DB upsert via entity handlers)
│   ├── aggregator.py        # InventoryAggregator
│   └── models.py            # Request/response models
└── users/
    ├── __init__.py
    ├── router.py             # GET /external/users, POST /external/users/sync
    ├── handler.py            # UserSyncHandler (fetch + merge + partial DB persist via AccountHandler)
    ├── aggregator.py         # UserAggregator
    └── models.py             # Request/response models
```

### URL Design (REST-Aligned)

```
# ── Inventory ──────────────────────────────────────────────────
GET  /external/inventory          → Fetch & merge from all configured providers (read-only preview)
POST /external/inventory/sync     → Fetch, merge, diff against DB, create/update entities

# ── Users ──────────────────────────────────────────────────────
GET  /external/users              → Fetch & merge user directory from all configured providers (live, full profile)
POST /external/users/sync         → Fetch, merge, diff against DB, create/update partial account records (source, source_id, email only)
```

**Why `/external/`**:
- Clear separation from `/entities/` (DB CRUD) and `/integrations/` (provider-specific endpoints).
- Communicates that these endpoints aggregate **external** data.
- Avoids overloading `/integrations/` which is per-provider.
- Aligns with the repo's vertical-slice module pattern: each URL prefix = one module directory.

**Why `/sync` as a sub-resource (not a separate verb)?**:
- `GET /external/inventory` = the resource (merged external view).
- `POST /external/inventory/sync` = trigger an action on that resource (persist to DB).
- This is the "controller" pattern in REST — a POST to a named action when the operation isn't a simple CRUD on the resource itself.

**Alternative considered**: `/sync/inventory` and `/directory/users` — rejected because they fragment the namespace. `/external/` groups both under one concept: "data fetched from outside."

---

## Detailed Design

### 1. IntegrationResolver — DB-Driven Provider Discovery

Replaces the manual credential-passing pattern. Reads all active integrations for the tenant from the DB and returns a typed map of provider → config.

```python
class IntegrationResolver:
    """Reads workspace integrations from DB and resolves provider configurations."""

    def __init__(self, db_client: DatabaseClient):
        self._db = db_client

    async def resolve(self, organization_id: uuid.UUID) -> dict[str, IntegrationConfig]:
        """Return active integrations keyed by provider_id."""
        integrations = await self._db.list(
            model=Integration,
            organization_id=str(organization_id),
        )
        return {
            i.provider_id: IntegrationConfig(
                connection_id=i.connection_id,
                metadata=i.integration_metadata or {},
            )
            for i in integrations
            if i.status == IntegrationStatus.Active
        }


class IntegrationConfig(BaseModel):
    connection_id: str | None = None
    metadata: dict = {}  # provider-specific config (e.g. {"customer_id": "..."} for Priority)
```

**Key benefit**: Adding a new provider = adding a row in the `integration` table. No code changes to the aggregator's credential-fetching logic.

### 2. Normalized Provider Responses

Each integration provider that participates in aggregation must return a **normalized** response. This is the contract between providers and aggregators.

```python
# external/common/models.py

class NormalizedAsset(BaseModel):
    """Normalized asset from any external provider."""
    source: str                    # provider_id
    source_id: str                 # ID in the external system
    serial: str | None = None
    sku: str | None = None         # product identifier
    product_name: str | None = None
    cost: float | None = None
    status: str | None = None
    tags: list[str] = []
    image_url: str | None = None

    # Relationships (by reference key, not FK)
    user_email: str | None = None       # assigned user
    site_name: str | None = None
    location_name: str | None = None
    storage_name: str | None = None
    supplier_name: str | None = None
    shipment_ref: str | None = None

class NormalizedUser(BaseModel):
    """Normalized user from any external provider."""
    source: str
    source_id: str
    email: str
    full_name: str | None = None
    active: bool = True
    phone: str | None = None
    department: str | None = None
    image_url: str | None = None
    tags: list[str] = []

class NormalizedInventory(BaseModel):
    """Full normalized inventory response from a single provider."""
    assets: list[NormalizedAsset] = []
    products: list[NormalizedProduct] = []
    sites: list[NormalizedSite] = []
    locations: list[NormalizedLocation] = []
    storages: list[NormalizedStorage] = []
    shipments: list[NormalizedShipment] = []
    suppliers: list[NormalizedSupplier] = []
```

Each integration provider adds a **normalizer** (or adapts its existing transformer) to produce these models. For example, Jamf's transformer would go from `JamfComputer → NormalizedAsset`. Priority's would go from `PriorityCustomerSerial → NormalizedAsset`.

### 3. Sync Flow (Shared Pattern — Inventory & Users)

Both inventory and user sync follow the same **read → fetch → diff → apply** pattern. The sync handler
reads current DB state, fetches external data, computes a diff, and applies creates/updates using
existing entity handlers. DB triggers handle history/changelog automatically.

```
POST /external/{inventory|users}/sync
    ↓
[Router] Extract org_id from request.state.auth
    ↓
[Handler] SyncHandler.sync(org_id)
    ↓
    ├── [DB Read] Load current entities for org from DB (via entity handler)
    │
    ├── [External Fetch]
    │   ├── IntegrationResolver.resolve(org_id) → provider configs
    │   └── Aggregator.fetch_all(configs) → parallel provider calls → merge with waterfall
    ↓
[Diff] Compare external (merged) vs DB (current)
    → Match by natural key (serial for assets, email for accounts, name for products/sites/etc.)
    → For each external entity:
        • Exists in DB with changes? → Update (via entity handler)
        • Exists in DB, no changes? → Skip
        • Not in DB?               → Create (via entity handler)
    ↓
[Response] Return sync summary { created: N, updated: N, unchanged: N }
```

**Key points**:
- **Entity handlers do the heavy lifting** — sync handler just computes the diff and delegates create/update calls.
- **DB triggers handle history** — no explicit changelog code needed in sync; existing `AuditMixin` + history tables do the job.
- **Lifecycle managed automatically** — as entities are created/updated through sync, their status transitions are tracked by existing DB infrastructure.
- **No separate "reconcile" step** — sync IS the reconcile. It always reads both sides and converges them.

### 4. Merge / Waterfall Logic (Inventory)

```python
class InventoryAggregator:
    # Lower index = higher priority (wins conflicts)
    PRIORITY = ["priority", "jamf", "jumpcloud"]

    def merge(self, results: dict[str, NormalizedInventory]) -> NormalizedInventory:
        """Merge multiple provider results. Higher-priority provider wins on serial conflict."""
        assets_by_serial: dict[str, NormalizedAsset] = {}
        products_by_sku: dict[str, NormalizedProduct] = {}
        # ... similar for other entities

        # Iterate LOW → HIGH priority so higher overwrites lower
        for provider in reversed(self.PRIORITY):
            inv = results.get(provider)
            if not inv:
                continue
            for asset in inv.assets:
                key = (asset.serial or asset.source_id).lower()
                assets_by_serial[key] = asset
            for product in inv.products:
                key = product.sku.lower()
                products_by_sku[key] = product
            # ... same pattern for sites, suppliers, etc.

        return NormalizedInventory(
            assets=list(assets_by_serial.values()),
            products=list(products_by_sku.values()),
            # ...
        )
```

**Key change from current**: Assets are now deduped by serial (natural key), not just appended. The merge key aligns with the DB's expected natural key.

### 5. User External Endpoints

**GET /external/users** — Live external user directory (full profile, no persistence):

```
GET /external/users
    ↓
[Router] Extract org_id from request.state.auth
    ↓
[Handler] UserHandler.list_external(org_id)
    ↓
[Resolver] IntegrationResolver.resolve(org_id) — filter to user-capable providers
    ↓
[Aggregator] UserAggregator.fetch_all(provider_configs)
    → Parallel calls to each provider
    → Each returns list[NormalizedUser]
    ↓
[Aggregator] UserAggregator.merge(provider_results)
    → Email-based dedup with waterfall priority
    ↓
[Response] Return list[NormalizedUser] (full profile: name, phone, department, image, etc.)
```

**POST /external/users/sync** — Persist minimal account references to DB:

Follows the shared sync pattern from section 3. The key difference: only `source`, `source_id`, and `email`
are written to the `account` table. All other profile fields are discarded during the DB write.

```
POST /external/users/sync
    ↓
[Sync Handler] Same read → fetch → diff → apply pattern
    ↓
[Diff] Match by email (natural key for accounts)
    → Exists in DB? → Update source/source_id if changed
    → Not in DB?    → Create account with (source, source_id, email) only
    ↓
[Response] Return sync summary { created: N, updated: N, unchanged: N }
```

**Caching (GET only)**: Use tenant-aware caching keyed on `(org_id, provider_hash)` instead of the current response-level `@cache`. TTL: 5 minutes (same as current, but now scoped correctly). Cache invalidation on integration config change is a future enhancement.

**Security constraint**: The `account` entity in DB only stores `source`, `source_id`, and `email`. Full user profile data (name, phone, department, image) comes from external providers on each GET request. This is by design — no PII persisted. The partial DB records exist solely to enable FK references (e.g., asset → account) and to ensure data is available even when external APIs are down.

### 6. Provider Registration

Instead of hardcoding provider instantiation in the aggregator, use a registry pattern:

```python
# external/common/registry.py

class ProviderRegistry:
    """Maps provider_id to a callable that creates the provider's fetch coroutine."""

    _inventory_providers: dict[str, Callable] = {}
    _user_providers: dict[str, Callable] = {}

    @classmethod
    def register_inventory(cls, provider_id: str):
        def decorator(fn):
            cls._inventory_providers[provider_id] = fn
            return fn
        return decorator

    @classmethod
    def get_inventory_fetcher(cls, provider_id: str) -> Callable | None:
        return cls._inventory_providers.get(provider_id)

# Usage in integration module:
# services/hook_core/integrations/jamf/normalizer.py
@ProviderRegistry.register_inventory("jamf")
async def fetch_jamf_inventory(config: IntegrationConfig) -> NormalizedInventory:
    provider = JamfProvider(credentials=JamfCredentials(...from config.metadata...))
    response = await provider.get_assets()
    return normalize_jamf_response(response)
```

**Trade-off**: A registry adds indirection. For the current number of providers (2 for inventory, 4 for users), explicit wiring in the aggregator is simpler and equally maintainable. **Recommend starting without the registry** and introducing it only when provider count exceeds ~6.

For the initial implementation, explicit wiring in the aggregator (like the current pattern but reading config from `IntegrationConfig` instead of request body) is fine:

```python
async def fetch_all(self, configs: dict[str, IntegrationConfig]) -> dict[str, NormalizedInventory]:
    coroutines = {}
    if "jamf" in configs:
        coroutines["jamf"] = self._fetch_jamf(configs["jamf"])
    if "jumpcloud" in configs:
        coroutines["jumpcloud"] = self._fetch_jumpcloud(configs["jumpcloud"])
    if "priority" in configs:
        coroutines["priority"] = self._fetch_priority(configs["priority"])
    return await self._gather(coroutines)
```

### 7. DB Sync via Entity Handlers

Sync handlers don't implement their own DB logic — they delegate to existing entity handlers
(`ProductHandler`, `AssetHandler`, `AccountHandler`, etc.) which already handle CRUD, validation,
history tracking (via DB triggers), and changelog.

**Inventory sync** operates on multiple entity types in dependency order:

```
1. Sync supporting entities first (each via its handler):
   Products   → match by (org_id, sku)   or (org_id, source, source_id)
   Suppliers  → match by (org_id, name)
   Sites      → match by (org_id, name)
   Locations  → match by (org_id, name, site_id)
   Storages   → match by (org_id, name)
   Shipments  → match by (org_id, name)

2. Build FK lookup from step 1 results (ref_key → db_uuid)

3. Sync assets (via AssetHandler):
   Match by (org_id, serial) — serial is the natural key
   Resolve product_id, supplier_id, site_id, etc. from FK lookup
   Create or update via handler
```

**User sync** is simpler — single entity type:

```
Sync accounts (via AccountHandler):
   Match by (org_id, email)
   Write only: source, source_id, email
   Create or update via handler
```

**What this gives us for free** (from existing entity handler infrastructure):
- History records via DB triggers
- Changelog generation
- Audit timestamps (created_at, updated_at via AuditMixin)
- Soft delete support
- Organization scoping

---

## Current vs. Proposed — Side by Side

| Aspect | Current | Proposed |
|---|---|---|
| **Credentials** | Passed in POST body per request | Read from `integration` table by org_id |
| **Org awareness** | None — no tenant scoping | Full — org_id from middleware auth |
| **Inventory persistence** | Returns JSON, no DB write | Writes to DB (upsert products, assets, etc.) |
| **User persistence** | Returns JSON (cached 5 min) | GET: Returns full profile (tenant-scoped cache). POST sync: persists `source`+`source_id`+`email` to `account` table. |
| **Provider response format** | Mixed (`AssetsResponse`, `PriorityCustomerSerial`, etc.) | Normalized (`NormalizedInventory`, `NormalizedUser`) |
| **Serial dedup** | Not done (assets appended) | By serial as natural key with waterfall |
| **URL structure** | `POST /inventory/sync`, `POST /users` | `GET /external/inventory`, `POST /external/inventory/sync`, `GET /external/users`, `POST /external/users/sync` |
| **REST compliance** | POST for reads, no clear resource naming | GET for reads, POST for mutations, resource-oriented |
| **Extensibility** | New provider = new credential model + aggregator edit | New provider = normalizer + integration DB row |
| **Caching** | Global response cache (not tenant-aware) | Tenant-scoped cache by org_id |
| **Error handling** | Silent skip (exceptions caught in `_gather`) | Same (keep), but add logging and sync summary reporting |

---

## Implementation Order

### Phase 1: Foundation
1. Create `services/hook_core/external/common/` module
2. Define `IntegrationResolver` and `IntegrationConfig`
3. Define normalized models (`NormalizedAsset`, `NormalizedUser`, `NormalizedInventory`)
4. Register routes under `/external/` in `router.py`

### Phase 2: Users (simpler — single entity type)
1. Create `external/users/` module
2. Implement `UserAggregator` with DB-driven config
3. Add normalizers to each user-capable provider (Okta, GWS, Entra, JumpCloud)
4. Wire `GET /external/users` endpoint with tenant-scoped caching
5. Implement `UserSyncHandler` — diff + create/update via `AccountHandler` (partial: source, source_id, email)
6. Wire `POST /external/users/sync` endpoint
7. Tests

### Phase 3: Inventory (multi-entity, FK resolution)
1. Create `external/inventory/` module
2. Add normalizers to inventory-capable providers (Jamf, JumpCloud, Priority)
3. Implement `InventoryAggregator` with serial-based dedup
4. Wire `GET /external/inventory` (preview)
5. Implement `InventorySyncHandler` — diff + create/update via entity handlers (dependency-ordered)
6. Wire `POST /external/inventory/sync`
7. Tests

### Phase 4: Cleanup
1. Deprecate/remove old `inventory/` and `users/` modules
2. Remove old `InventoryCredentials`, `UsersCredentials` models
3. Update main `router.py` to remove old routes

---

## Note on Lifecycle Management

There is no separate "reconcile" step. Sync **is** the reconcile — it reads both DB and external state,
diffs them, and applies creates/updates via entity handlers. Since the DB already has triggers for history
tracking and the entity handlers manage audit trails, lifecycle transitions are captured automatically
as entities progress through sync cycles. No additional infrastructure needed.
