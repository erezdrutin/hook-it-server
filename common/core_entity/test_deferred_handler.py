"""Tests for DeferredTaskHandler."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from common.core_entity.deferred_handler import DeferredTaskHandler
from common.core_entity.enums import TaskOperation, TaskRecurrence, TaskType

ORGANIZATION_ID = "org-123"
USER_ID = "user-456"


class TestDeferredTaskHandler:
    """Test suite for DeferredTaskHandler."""

    def _make_handler(self) -> tuple[DeferredTaskHandler, MagicMock]:
        """Return a (handler, mock_db_client) pair."""
        mock_db_client = MagicMock()
        mock_entity_model = MagicMock()
        handler = DeferredTaskHandler(
            db_client=mock_db_client,
            entity_model=mock_entity_model,
            task_type=TaskType.PRODUCT,
            pending_status="Pending",
        )
        return handler, mock_db_client

    # ---------------------------------------------------------------------------
    # is_future
    # ---------------------------------------------------------------------------

    def test_is_future_with_future_aware_datetime(self) -> None:
        future_dt = datetime.now(tz=timezone.utc) + timedelta(hours=1)
        assert DeferredTaskHandler.is_future(future_dt) is True

    def test_is_future_with_past_aware_datetime(self) -> None:
        past_dt = datetime.now(tz=timezone.utc) - timedelta(hours=1)
        assert DeferredTaskHandler.is_future(past_dt) is False

    def test_is_future_with_future_naive_datetime(self) -> None:
        future_dt = datetime.now(tz=timezone.utc).replace(tzinfo=None) + timedelta(hours=1)
        assert DeferredTaskHandler.is_future(future_dt) is True

    def test_is_future_with_past_naive_datetime(self) -> None:
        past_dt = datetime.now(tz=timezone.utc).replace(tzinfo=None) - timedelta(hours=1)
        assert DeferredTaskHandler.is_future(past_dt) is False

    def test_is_future_with_current_time(self) -> None:
        now = datetime.now(tz=timezone.utc)
        # Current time should be considered not future
        assert DeferredTaskHandler.is_future(now) is False

    # ---------------------------------------------------------------------------
    # _build_task
    # ---------------------------------------------------------------------------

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

    # ---------------------------------------------------------------------------
    # _create_tasks
    # ---------------------------------------------------------------------------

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

    # ---------------------------------------------------------------------------
    # process_bulk_create
    # ---------------------------------------------------------------------------

    @pytest.mark.asyncio
    async def test_process_bulk_create_separates_immediate_and_deferred(self) -> None:
        handler, _ = self._make_handler()
        future_dt = datetime.now(tz=timezone.utc) + timedelta(hours=1)
        past_dt = datetime.now(tz=timezone.utc) - timedelta(hours=1)

        items = [
            SimpleNamespace(model_dump=lambda exclude_none=False: {"name": "Immediate", "modified_at": past_dt}),
            SimpleNamespace(model_dump=lambda exclude_none=False: {"name": "Deferred", "modified_at": future_dt}),
            SimpleNamespace(model_dump=lambda exclude_none=False: {"name": "NoDate"}),
        ]

        immediate_items, deferred_metadata = await handler.process_bulk_create(items, "Active")

        assert len(immediate_items) == 3
        assert immediate_items[0]["name"] == "Immediate"
        assert immediate_items[0].get("status") is None
        assert immediate_items[1]["name"] == "Deferred"
        assert immediate_items[1]["status"] == "Pending"
        assert immediate_items[2]["name"] == "NoDate"
        assert len(deferred_metadata) == 1
        assert deferred_metadata[0] == (future_dt, 1)

    @pytest.mark.asyncio
    async def test_process_bulk_create_all_deferred(self) -> None:
        handler, _ = self._make_handler()
        future_dt1 = datetime.now(tz=timezone.utc) + timedelta(hours=1)
        future_dt2 = datetime.now(tz=timezone.utc) + timedelta(hours=2)

        items = [
            SimpleNamespace(model_dump=lambda exclude_none=False: {"name": "Item1", "modified_at": future_dt1}),
            SimpleNamespace(model_dump=lambda exclude_none=False: {"name": "Item2", "modified_at": future_dt2}),
        ]

        immediate_items, deferred_metadata = await handler.process_bulk_create(items, "Active")

        assert len(immediate_items) == 2
        assert all(item["status"] == "Pending" for item in immediate_items)
        assert len(deferred_metadata) == 2

    # ---------------------------------------------------------------------------
    # schedule_bulk_create_tasks
    # ---------------------------------------------------------------------------

    @pytest.mark.asyncio
    @patch("services.hook_core.entities.tasks.router.get_handler")
    async def test_schedule_bulk_create_tasks_creates_tasks_for_deferred(self, mock_get_handler) -> None:
        handler, _ = self._make_handler()
        mock_task_handler = MagicMock()
        mock_tasks = [SimpleNamespace(id=uuid.uuid4()), SimpleNamespace(id=uuid.uuid4())]
        mock_task_handler.create = AsyncMock(return_value=mock_tasks)
        mock_get_handler.return_value = mock_task_handler

        future_dt1 = datetime.now(tz=timezone.utc) + timedelta(hours=1)
        future_dt2 = datetime.now(tz=timezone.utc) + timedelta(hours=2)
        records = [SimpleNamespace(id=uuid.uuid4()), SimpleNamespace(id=uuid.uuid4())]
        deferred_metadata = [(future_dt1, 0), (future_dt2, 1)]

        result = await handler.schedule_bulk_create_tasks(
            records, deferred_metadata, "Active", ORGANIZATION_ID, USER_ID
        )

        assert len(result) == 2
        mock_task_handler.create.assert_awaited_once()
        call_args = mock_task_handler.create.call_args
        tasks_arg = call_args.args[0]
        assert len(tasks_arg) == 2

    # ---------------------------------------------------------------------------
    # process_bulk_update
    # ---------------------------------------------------------------------------

    @pytest.mark.asyncio
    @patch("services.hook_core.entities.tasks.router.get_handler")
    async def test_process_bulk_update_separates_immediate_and_deferred(self, mock_get_handler) -> None:
        handler, _ = self._make_handler()
        mock_task_handler = MagicMock()
        mock_task_handler.create = AsyncMock(return_value=[])
        mock_get_handler.return_value = mock_task_handler

        future_dt = datetime.now(tz=timezone.utc) + timedelta(hours=1)
        entity_id1 = uuid.uuid4()
        entity_id2 = uuid.uuid4()

        items = [
            {"id": entity_id1, "name": "Immediate"},
            {"id": entity_id2, "name": "Deferred", "modified_at": future_dt},
        ]

        immediate_items, deferred_tasks = await handler.process_bulk_update(items, ORGANIZATION_ID, USER_ID)

        assert len(immediate_items) == 1
        assert immediate_items[0]["id"] == entity_id1
        assert "modified_at" not in immediate_items[0]

    # ---------------------------------------------------------------------------
    # process_bulk_delete
    # ---------------------------------------------------------------------------

    @pytest.mark.asyncio
    @patch("services.hook_core.entities.tasks.router.get_handler")
    async def test_process_bulk_delete_creates_tasks_for_future_date(self, mock_get_handler) -> None:
        handler, _ = self._make_handler()
        mock_task_handler = MagicMock()
        mock_tasks = [SimpleNamespace(id=uuid.uuid4()), SimpleNamespace(id=uuid.uuid4())]
        mock_task_handler.create = AsyncMock(return_value=mock_tasks)
        mock_get_handler.return_value = mock_task_handler

        future_dt = datetime.now(tz=timezone.utc) + timedelta(hours=1)
        entity_ids = [uuid.uuid4(), uuid.uuid4()]

        result = await handler.process_bulk_delete(entity_ids, future_dt, ORGANIZATION_ID, USER_ID)

        assert result is not None
        assert len(result) == 2
        mock_task_handler.create.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_process_bulk_delete_returns_none_for_immediate(self) -> None:
        handler, _ = self._make_handler()
        past_dt = datetime.now(tz=timezone.utc) - timedelta(hours=1)
        entity_ids = [uuid.uuid4(), uuid.uuid4()]

        result = await handler.process_bulk_delete(entity_ids, past_dt, ORGANIZATION_ID, USER_ID)

        assert result is None
