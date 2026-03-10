# Entity Test Suite Updates

Updates required for `test_handler.py` and `test_deferred_handler.py` after the API normalization.

---

## 1. `test_handler.py` — `BaseEntityHandlerTest`

### 1a. Rename `get` tests → unified `get` (with/without IDs)

The old `get` method was `handler.get(entity_id, org_id)`. The new signature is:
```python
handler.get(organization_id, *, ids: list[uuid.UUID] | None = None, limit=100, offset=0)
```

**`test_get_returns_response`** — change to test fetching by IDs:
```python
# Old:
result = await handler.get(entity_id, ORGANIZATION_ID)
assert isinstance(result, self.response_model)

# New:
mock_db.get_many = AsyncMock(return_value=[record])
result = await handler.get(ORGANIZATION_ID, ids=[entity_id])
assert len(result) == 1
assert isinstance(result[0], self.response_model)
assert result[0].id == entity_id
```

**`test_get_calls_db_with_correct_args`** — assert `get_many` called:
```python
# Old:
mock_db.get.assert_awaited_once_with(self.entity_model, entity_id, ORGANIZATION_ID)

# New:
mock_db.get_many = AsyncMock(return_value=[record])
await handler.get(ORGANIZATION_ID, ids=[entity_id])
mock_db.get_many.assert_awaited_once_with(self.entity_model, [entity_id], ORGANIZATION_ID)
```

**`test_get_propagates_record_not_found`** — update mock target:
```python
# Old:
mock_db.get = AsyncMock(side_effect=RecordNotFoundException(...))
await handler.get(uuid.uuid4(), ORGANIZATION_ID)

# New:
mock_db.get_many = AsyncMock(side_effect=RecordNotFoundException(...))
await handler.get(ORGANIZATION_ID, ids=[uuid.uuid4()])
```

### 1b. Rename `list` section → `get` without IDs (list-all behavior)

The old `list` method was `handler.list(org_id, limit=..., offset=...)`. Now it's just `get` with no `ids`.

**`test_list_returns_list_of_responses`**:
```python
# Old:
mock_db.list = AsyncMock(return_value=records)
results = await handler.list(ORGANIZATION_ID)

# New (same mock, different call):
mock_db.list = AsyncMock(return_value=records)
results = await handler.get(ORGANIZATION_ID)
```
Assertions unchanged.

**`test_list_passes_pagination_args`**:
```python
# Old:
await handler.list(ORGANIZATION_ID, limit=25, offset=50)
mock_db.list.assert_awaited_once_with(self.entity_model, ORGANIZATION_ID, limit=25, offset=50)

# New:
await handler.get(ORGANIZATION_ID, limit=25, offset=50)
mock_db.list.assert_awaited_once_with(self.entity_model, ORGANIZATION_ID, limit=25, offset=50)
```

**`test_list_returns_empty_list_when_no_records`**:
```python
# Old:
results = await handler.list(ORGANIZATION_ID)

# New:
results = await handler.get(ORGANIZATION_ID)
```

### 1c. Update `create` tests — now accepts list

The old method was `handler.create(payload, org_id, user_id)` (single item).
The new method is `handler.create(items: list, org_id, user_id)`.

**`test_create_returns_response`**:
```python
# Old:
mock_db.create = AsyncMock(return_value=record)
result = await handler.create(payload, ORGANIZATION_ID, USER_ID)
assert isinstance(result, self.response_model)

# New:
mock_db.bulk_create = AsyncMock(return_value=[record])
results = await handler.create([payload], ORGANIZATION_ID, USER_ID)
assert len(results) == 1
assert isinstance(results[0], self.response_model)
```

**`test_create_calls_db_with_payload_data`**:
```python
# Old:
mock_db.create = AsyncMock(return_value=record)
await handler.create(payload, ORGANIZATION_ID, USER_ID)
call_kwargs = mock_db.create.call_args

# New:
mock_db.bulk_create = AsyncMock(return_value=[record])
await handler.create([payload], ORGANIZATION_ID, USER_ID)
call_kwargs = mock_db.bulk_create.call_args
assert call_kwargs.args[0] is self.entity_model
# items_arg is now a list of dicts (from model_dump via deferred_handler.process_bulk_create)
assert call_kwargs.args[2] == ORGANIZATION_ID
assert call_kwargs.args[3] == USER_ID
```

### 1d. Update `update` tests — now accepts list of dicts

The old method was `handler.update(entity_id, payload, org_id, user_id)`.
The new method is `handler.update(items: list, org_id, user_id)` where items are update models or dicts with `id` key.

**`test_update_returns_updated_response`**:
```python
# Old:
mock_db.update = AsyncMock(return_value=updated_record)
result = await handler.update(entity_id, payload, ORGANIZATION_ID, USER_ID)
assert isinstance(result, self.response_model)

# New:
items = [{"id": entity_id, **self._get_update_payload()}]
mock_db.bulk_update = AsyncMock(return_value=[updated_record])
results = await handler.update(items, ORGANIZATION_ID, USER_ID)
assert len(results) == 1
assert isinstance(results[0], self.response_model)
assert results[0].id == entity_id
```

**`test_update_only_sends_set_fields`**:
```python
# Old:
payload = self.update_model(**self._get_partial_update_payload())
await handler.update(entity_id, payload, ORGANIZATION_ID, USER_ID)
call_kwargs = mock_db.update.call_args

# New:
items = [{"id": entity_id, **self._get_partial_update_payload()}]
mock_db.bulk_update = AsyncMock(return_value=[factory(entity_id=entity_id)])
await handler.update(items, ORGANIZATION_ID, USER_ID)
call_kwargs = mock_db.bulk_update.call_args
# items_arg is call_kwargs.args[1], which is the list of dicts
```

**`test_update_propagates_record_not_found`**:
```python
# Old:
mock_db.update = AsyncMock(side_effect=RecordNotFoundException(...))
await handler.update(uuid.uuid4(), self.update_model(), ORGANIZATION_ID, USER_ID)

# New:
mock_db.bulk_update = AsyncMock(side_effect=RecordNotFoundException(...))
await handler.update([{"id": uuid.uuid4(), **self._get_update_payload()}], ORGANIZATION_ID, USER_ID)
```

### 1e. Update `delete` tests — now accepts list of UUIDs

The old method was `handler.delete(entity_id, org_id, user_id)`.
The new method is `handler.delete(record_ids: list[uuid.UUID], org_id, user_id, *, modified_at=None)`.

**`test_delete_returns_archived_response`**:
```python
# Old:
mock_db.delete = AsyncMock(return_value=archived_record)
result = await handler.delete(entity_id, ORGANIZATION_ID, USER_ID)
assert isinstance(result, self.response_model)

# New:
mock_db.bulk_delete = AsyncMock(return_value=[archived_record])
results = await handler.delete([entity_id], ORGANIZATION_ID, USER_ID)
assert len(results) == 1
assert isinstance(results[0], self.response_model)
```

**`test_delete_calls_db_with_correct_args`**:
```python
# Old:
await handler.delete(entity_id, ORGANIZATION_ID, USER_ID)
mock_db.delete.assert_awaited_once_with(self.entity_model, entity_id, ORGANIZATION_ID, USER_ID)

# New:
mock_db.bulk_delete = AsyncMock(return_value=[factory(entity_id=entity_id, archived=True)])
await handler.delete([entity_id], ORGANIZATION_ID, USER_ID)
mock_db.bulk_delete.assert_awaited_once_with(self.entity_model, [entity_id], ORGANIZATION_ID, USER_ID)
```

**`test_delete_propagates_record_not_found`**:
```python
# Old:
mock_db.delete = AsyncMock(side_effect=RecordNotFoundException(...))
await handler.delete(uuid.uuid4(), ORGANIZATION_ID, USER_ID)

# New:
mock_db.bulk_delete = AsyncMock(side_effect=RecordNotFoundException(...))
await handler.delete([uuid.uuid4()], ORGANIZATION_ID, USER_ID)
```

### 1f. Rename `bulk_create` → `create` (already covered)

The `bulk_create` tests are now redundant with the updated `create` tests since `create` IS bulk.
**Remove the entire `bulk_create` test section** (lines 238-269). The `create` tests above already cover the list-based behavior.

### 1g. Rename `bulk_update` → `update` (already covered)

**Remove the entire `bulk_update` test section** (lines 271-310). The `update` tests above already cover it.

Note: the old `bulk_update` tests passed raw dicts (not pydantic models) which is how the deferred handler returns immediate items. Since `process_bulk_update` does `item.model_dump()` or passes through dicts, both paths work. The `update` tests should cover both patterns.

### 1h. Rename `bulk_delete` → `delete` (already covered)

**Remove the entire `bulk_delete` test section** (lines 312-345). The `delete` tests above already cover it.

### 1i. Rename `list_history` → `get_history`

The old method was `handler.list_history(org_id, limit=..., offset=...)`.
The new method is `handler.get_history(org_id, *, entity_ids=None, limit=100, offset=0)`.

**`test_list_history_returns_raw_records`**:
```python
# Old:
result = await handler.list_history(ORGANIZATION_ID)
mock_db.list_history.assert_awaited_once_with(self.history_model, ORGANIZATION_ID, limit=100, offset=0)

# New:
result = await handler.get_history(ORGANIZATION_ID)
mock_db.list_history.assert_awaited_once_with(
    self.history_model, ORGANIZATION_ID, limit=100, offset=0, entity_ids=None
)
```

**`test_list_history_passes_pagination_args`**:
```python
# Old:
await handler.list_history(ORGANIZATION_ID, limit=25, offset=50)
mock_db.list_history.assert_awaited_once_with(self.history_model, ORGANIZATION_ID, limit=25, offset=50)

# New:
await handler.get_history(ORGANIZATION_ID, limit=25, offset=50)
mock_db.list_history.assert_awaited_once_with(
    self.history_model, ORGANIZATION_ID, limit=25, offset=50, entity_ids=None
)
```

**`test_list_history_returns_empty_list_when_no_records`**:
```python
# Old:
result = await handler.list_history(ORGANIZATION_ID)

# New:
result = await handler.get_history(ORGANIZATION_ID)
```

**Add new test — `test_get_history_with_entity_ids`**:
```python
@pytest.mark.asyncio
async def test_get_history_with_entity_ids(self) -> None:
    handler, mock_db = self._make_handler()
    entity_ids = [uuid.uuid4(), uuid.uuid4()]
    mock_db.list_history = AsyncMock(return_value=[])

    await handler.get_history(ORGANIZATION_ID, entity_ids=entity_ids)

    mock_db.list_history.assert_awaited_once_with(
        self.history_model, ORGANIZATION_ID, limit=100, offset=0, entity_ids=entity_ids
    )
```

### 1j. Rename `get_entity_history` → covered by `get_history` with IDs

**Remove the entire `get_entity_history` test section** (lines 381-419). This is now covered by `test_get_history_with_entity_ids` above.

---

## 2. `test_deferred_handler.py` — `TestDeferredTaskHandler`

### 2a. Remove all `create_deferred_task` tests

The `create_deferred_task` method no longer exists. It was split into:
- `_build_task` (sync, private) — builds a `TaskCreate` pydantic model
- `_create_tasks` (async, private) — persists a list of tasks via bulk `create`

**Remove tests** (lines 59-204):
- `test_create_deferred_task_without_entity_id`
- `test_create_deferred_task_with_entity_id`
- `test_create_deferred_task_generates_correct_cron`
- `test_create_deferred_task_passes_organization_and_user`
- `test_create_deferred_task_with_custom_pending_status`

### 2b. Add `_build_task` tests (replace the removed tests)

`_build_task` is synchronous and returns a `TaskCreate` model. No mocking needed.

```python
def test_build_task_without_entity_id(self) -> None:
    handler, _ = self._make_handler()
    scheduled_at = datetime(2026, 3, 15, 10, 30, 0)
    payload = {"name": "Test Product"}

    task = handler._build_task(
        operation=TaskOperation.CREATE,
        payload=payload,
        scheduled_at=scheduled_at,
    )

    assert task.task_type == TaskType.PRODUCT
    assert task.operation == TaskOperation.CREATE
    assert task.recurrence == TaskRecurrence.ONE_TIME
    assert task.payload == payload
    assert task.schedule == "30 10 15 3 *"

def test_build_task_with_entity_id(self) -> None:
    handler, _ = self._make_handler()
    entity_id = uuid.uuid4()
    scheduled_at = datetime(2026, 3, 15, 10, 30, 0)
    payload = {"status": "Active"}

    task = handler._build_task(
        operation=TaskOperation.UPDATE,
        payload=payload,
        scheduled_at=scheduled_at,
        entity_id=entity_id,
    )

    assert task.payload == {**payload, "entity_id": str(entity_id)}

def test_build_task_generates_correct_cron(self) -> None:
    handler, _ = self._make_handler()
    scheduled_at = datetime(2026, 12, 25, 23, 59, 0)

    task = handler._build_task(
        operation=TaskOperation.DELETE,
        payload={},
        scheduled_at=scheduled_at,
    )

    assert task.schedule == "59 23 25 12 *"
```

### 2c. Add `_create_tasks` tests

```python
@pytest.mark.asyncio
@patch("services.hook_core.entities.tasks.router.get_handler")
async def test_create_tasks_calls_handler_with_list(self, mock_get_handler) -> None:
    handler, _ = self._make_handler()
    mock_task_handler = MagicMock()
    mock_results = [SimpleNamespace(id=uuid.uuid4()), SimpleNamespace(id=uuid.uuid4())]
    mock_task_handler.create = AsyncMock(return_value=mock_results)
    mock_get_handler.return_value = mock_task_handler

    tasks = [MagicMock(), MagicMock()]
    result = await handler._create_tasks(tasks, ORGANIZATION_ID, USER_ID)

    assert result == mock_results
    mock_task_handler.create.assert_awaited_once_with(tasks, ORGANIZATION_ID, USER_ID)

@pytest.mark.asyncio
async def test_create_tasks_returns_empty_list_for_no_tasks(self) -> None:
    handler, _ = self._make_handler()

    result = await handler._create_tasks([], ORGANIZATION_ID, USER_ID)

    assert result == []
```

### 2d. Note on `entity_id` pending status marking

The old `create_deferred_task` would mark an entity as pending via `db_client.update(...)` when `entity_id` was provided. This logic was removed during the refactor since `_build_task` is pure and `_create_tasks` only persists tasks.

If this behavior is still needed, it should be handled at the call sites (`schedule_bulk_create_tasks` already sets pending status via `process_bulk_create`). The tests for this (`test_create_deferred_task_with_entity_id` checking `mock_db.update`, `test_create_deferred_task_with_custom_pending_status`) can be dropped — the pending status is set in `process_bulk_create` (line 68: `payload["status"] = self.pending_status`) before the record is even created.

---

## Summary

| File | Tests Removed | Tests Added | Tests Modified |
|---|---|---|---|
| `test_handler.py` | 9 (bulk_create ×2, bulk_update ×3, bulk_delete ×3, get_entity_history ×3) | 1 (`test_get_history_with_entity_ids`) | 12 (get ×3, list ×3, create ×2, update ×3, delete ×3, list_history ×3) |
| `test_deferred_handler.py` | 5 (all `create_deferred_task` tests) | 5 (`_build_task` ×3, `_create_tasks` ×2) | 0 |
