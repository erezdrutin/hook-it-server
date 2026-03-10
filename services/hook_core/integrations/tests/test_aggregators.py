"""Tests for the BaseAggregator abstract base class."""

import pytest

from services.hook_core.integrations.common.aggregators import BaseAggregator


class _StubAggregator(BaseAggregator[None, list, list]):
    async def get_all(self, credentials: None) -> dict[str, list]:
        return {}

    def merge(self, provider_results: dict[str, list]) -> list:
        return []


class TestBaseAggregatorGather:
    @pytest.mark.asyncio
    async def test_empty_coroutines_returns_empty(self):
        result = await BaseAggregator._gather({})
        assert result == {}

    @pytest.mark.asyncio
    async def test_successful_coroutine_is_included(self):
        async def _ok():
            return [1, 2, 3]

        result = await BaseAggregator._gather({"provider": _ok()})
        assert result == {"provider": [1, 2, 3]}

    @pytest.mark.asyncio
    async def test_failing_coroutine_is_excluded(self):
        async def _ok():
            return "ok"

        async def _fail():
            raise RuntimeError("boom")

        result = await BaseAggregator._gather({"good": _ok(), "bad": _fail()})
        assert "good" in result
        assert "bad" not in result

    @pytest.mark.asyncio
    async def test_all_failing_returns_empty(self):
        async def _fail():
            raise ValueError("nope")

        result = await BaseAggregator._gather({"a": _fail(), "b": _fail()})
        assert result == {}

    @pytest.mark.asyncio
    async def test_multiple_successful_coroutines_all_included(self):
        async def _data(value):
            return value

        result = await BaseAggregator._gather({"source_a": _data(["x"]), "source_b": _data(["y"])})
        assert result == {"source_a": ["x"], "source_b": ["y"]}

    @pytest.mark.asyncio
    async def test_partial_failure_includes_only_successes(self):
        async def _ok():
            return "data"

        async def _fail():
            raise Exception("network error")

        result = await BaseAggregator._gather({"ok_provider": _ok(), "fail_provider": _fail()})
        assert len(result) == 1
        assert result["ok_provider"] == "data"


class TestBaseAggregatorSync:
    @pytest.mark.asyncio
    async def test_sync_calls_get_all_then_merge(self):
        result = await _StubAggregator().sync(None)
        assert result == []
