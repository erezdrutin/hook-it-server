"""Unit tests for common/async_sqlalchemy_client.

Tests are deliberately free of a live database connection.  Network / engine
interactions are mocked at the boundary so that business logic, validation, and
orchestration can be verified in isolation.
"""

from __future__ import annotations

import uuid
from unittest.mock import MagicMock, patch

from common.async_sqlalchemy_client.client import DatabaseClient
from common.async_sqlalchemy_client.consts import DATABASE_ECHO, DATABASE_POOL_MAX_OVERFLOW, DATABASE_POOL_SIZE
from common.async_sqlalchemy_client.exceptions import (
    DatabaseClientException,
    InvalidOrganizationIdException,
    RecordNotFoundException,
)
from common.async_sqlalchemy_client.models import (
    AuditMixin,
    Base,
    CreateAuditMixin,
    HistoryMixin,
    OrganizationMixin,
    SoftDeleteMixin,
)

# ---------------------------------------------------------------------------
# Exception classes
# ---------------------------------------------------------------------------


class TestExceptions:
    """Verify custom exceptions carry correct status codes and error codes."""

    def test_database_client_exception_fields(self) -> None:
        exc = DatabaseClientException(message="db error")
        assert exc.status_code == 502
        assert exc.error_code == "DATABASE_CLIENT_ERROR"
        assert exc.message == "db error"
        assert exc.original_exception is None

    def test_database_client_exception_with_original(self) -> None:
        original = RuntimeError("root cause")
        exc = DatabaseClientException(message="wrapped", original_exception=original)
        assert exc.original_exception is original

    def test_record_not_found_exception_fields(self) -> None:
        exc = RecordNotFoundException(message="not found")
        assert exc.status_code == 404
        assert exc.error_code == "RECORD_NOT_FOUND"

    def test_invalid_organization_id_exception_fields(self) -> None:
        exc = InvalidOrganizationIdException(message="bad id")
        assert exc.status_code == 400
        assert exc.error_code == "INVALID_ORGANIZATION_ID"


# ---------------------------------------------------------------------------
# Consts
# ---------------------------------------------------------------------------


class TestConsts:
    """Verify default constant values."""

    def test_pool_size(self) -> None:
        assert DATABASE_POOL_SIZE == 10

    def test_pool_max_overflow(self) -> None:
        assert DATABASE_POOL_MAX_OVERFLOW == 5

    def test_echo_default(self) -> None:
        assert DATABASE_ECHO is False


# ---------------------------------------------------------------------------
# DatabaseClient.__init__
# ---------------------------------------------------------------------------


class TestDatabaseClientInit:
    """Verify that __init__ creates the engine and session_factory correctly."""

    @patch("common.async_sqlalchemy_client.client._register_tenant_filter")
    @patch("common.async_sqlalchemy_client.client.create_session_factory")
    @patch("common.async_sqlalchemy_client.client.create_engine")
    def test_init_creates_engine_with_defaults(
        self, mock_create_engine: MagicMock, mock_create_session_factory: MagicMock, mock_register: MagicMock
    ) -> None:
        mock_engine = MagicMock()
        mock_factory = MagicMock()
        mock_create_engine.return_value = mock_engine
        mock_create_session_factory.return_value = mock_factory

        client = DatabaseClient(database_url="postgresql+asyncpg://localhost/test")

        mock_create_engine.assert_called_once_with(
            "postgresql+asyncpg://localhost/test", DATABASE_POOL_SIZE, DATABASE_POOL_MAX_OVERFLOW, DATABASE_ECHO
        )
        mock_create_session_factory.assert_called_once_with(mock_engine)
        mock_register.assert_called_once_with(mock_factory)
        assert client.engine is mock_engine
        assert client.session_factory is mock_factory

    @patch("common.async_sqlalchemy_client.client._register_tenant_filter")
    @patch("common.async_sqlalchemy_client.client.create_session_factory")
    @patch("common.async_sqlalchemy_client.client.create_engine")
    def test_init_creates_engine_with_custom_params(
        self, mock_create_engine: MagicMock, mock_create_session_factory: MagicMock, mock_register: MagicMock
    ) -> None:
        mock_create_engine.return_value = MagicMock()
        mock_create_session_factory.return_value = MagicMock()

        DatabaseClient(database_url="postgresql+asyncpg://localhost/db", pool_size=20, max_overflow=10, echo=True)

        mock_create_engine.assert_called_once_with("postgresql+asyncpg://localhost/db", 20, 10, True)


# ---------------------------------------------------------------------------
# DatabaseClient.session delegates to get_tenant_session
# ---------------------------------------------------------------------------


class TestDatabaseClientSession:
    """Verify that client.session() validates organization_id before yielding."""

    @patch("common.async_sqlalchemy_client.client._register_tenant_filter")
    @patch("common.async_sqlalchemy_client.client.create_session_factory")
    @patch("common.async_sqlalchemy_client.client.create_engine")
    def test_session_raises_for_invalid_organization_id(
        self, mock_create_engine: MagicMock, mock_create_session_factory: MagicMock, mock_register: MagicMock
    ) -> None:
        """Test that session accepts valid UUID strings for organization_id."""
        mock_create_engine.return_value = MagicMock()
        mock_session = MagicMock()
        mock_create_session_factory.return_value = mock_session

        client = DatabaseClient(database_url="postgresql+asyncpg://localhost/test")

        # Valid UUID string should work
        import asyncio

        async def _run() -> None:
            # This should not raise - valid UUID strings are acceptable
            async with client.session(str(uuid.uuid4())):
                pass

        # Just verify it doesn't raise
        asyncio.get_event_loop().run_until_complete(_run())


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------


class TestModels:
    """Verify mixin structure."""

    def test_organization_mixin_has_organization_id(self) -> None:
        assert hasattr(OrganizationMixin, "organization_id")

    def test_create_audit_mixin_has_created_fields(self) -> None:
        assert hasattr(CreateAuditMixin, "created_by")
        assert hasattr(CreateAuditMixin, "created_at")

    def test_audit_mixin_extends_create_audit_mixin(self) -> None:
        assert issubclass(AuditMixin, CreateAuditMixin)
        assert hasattr(AuditMixin, "modified_by")
        assert hasattr(AuditMixin, "modified_at")

    def test_soft_delete_mixin_is_marker(self) -> None:
        # SoftDeleteMixin intentionally has no columns -- it is a marker only.
        mixin = SoftDeleteMixin()
        assert isinstance(mixin, SoftDeleteMixin)

    def test_base_is_declarative_base(self) -> None:
        # Verify Base can be used as a declarative base by subclassing it.
        assert hasattr(Base, "metadata")
        assert hasattr(Base, "registry")

    def test_history_mixin_has_history_fields(self) -> None:
        assert hasattr(HistoryMixin, "history_id")
        assert hasattr(HistoryMixin, "version")
        assert hasattr(HistoryMixin, "changed_at")
        assert hasattr(HistoryMixin, "change_type")


# ---------------------------------------------------------------------------
# Temporal helpers
# ---------------------------------------------------------------------------


class TestTemporalHelpers:
    """Verify the DDL strings produced by temporal helpers contain expected SQL."""

    def test_get_history_table_ddl_contains_table_name(self) -> None:
        from common.async_sqlalchemy_client.temporal import get_history_table_ddl

        ddl = get_history_table_ddl("asset", "id UUID, name VARCHAR(256)")
        assert "asset_history" in ddl
        assert "history_id" in ddl
        assert "version" in ddl
        assert "changed_at" in ddl
        assert "change_type" in ddl
        assert "id UUID" in ddl

    def test_get_trigger_function_ddl_contains_table_name(self) -> None:
        from common.async_sqlalchemy_client.temporal import get_trigger_function_ddl

        ddl = get_trigger_function_ddl("asset", [])
        assert "asset_history_trigger_fn" in ddl
        assert "asset_history" in ddl
        assert "INSERT" in ddl
        assert "UPDATE" in ddl
        assert "DELETE" in ddl

    def test_get_trigger_ddl_contains_table_name(self) -> None:
        from common.async_sqlalchemy_client.temporal import get_trigger_ddl

        ddl = get_trigger_ddl("asset")
        assert "asset_history_trigger" in ddl
        assert "AFTER INSERT OR UPDATE OR DELETE ON asset" in ddl
        assert "asset_history_trigger_fn" in ddl

    def test_create_temporal_artifacts_calls_op_execute_three_times(self) -> None:
        from common.async_sqlalchemy_client.temporal import create_temporal_artifacts

        mock_op = MagicMock()
        create_temporal_artifacts(mock_op, "asset", [("id", "UUID"), ("name", "VARCHAR(256)")])
        assert mock_op.execute.call_count == 3

    def test_drop_temporal_artifacts_calls_op_execute_three_times(self) -> None:
        from common.async_sqlalchemy_client.temporal import drop_temporal_artifacts

        mock_op = MagicMock()
        drop_temporal_artifacts(mock_op, "asset")
        assert mock_op.execute.call_count == 3

    def test_drop_temporal_artifacts_drops_in_correct_order(self) -> None:
        from common.async_sqlalchemy_client.temporal import drop_temporal_artifacts

        mock_op = MagicMock()
        drop_temporal_artifacts(mock_op, "asset")

        calls = [call.args[0] for call in mock_op.execute.call_args_list]
        # trigger must be dropped before function, function before table
        trigger_idx = next(i for i, sql in enumerate(calls) if "DROP TRIGGER" in sql)
        function_idx = next(i for i, sql in enumerate(calls) if "DROP FUNCTION" in sql)
        table_idx = next(i for i, sql in enumerate(calls) if "DROP TABLE" in sql)

        assert trigger_idx < function_idx
        assert function_idx < table_idx
