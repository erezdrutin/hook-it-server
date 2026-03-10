from __future__ import annotations

import uuid
from contextlib import AbstractAsyncContextManager
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from common.async_sqlalchemy_client.consts import DATABASE_ECHO, DATABASE_POOL_MAX_OVERFLOW, DATABASE_POOL_SIZE
from common.async_sqlalchemy_client.exceptions import RecordNotFoundException
from common.async_sqlalchemy_client.models import Base
from common.async_sqlalchemy_client.session import (
    _register_tenant_filter,
    create_engine,
    create_session_factory,
    get_tenant_session,
)

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker


class DatabaseClient:
    """Async database client providing tenant-scoped CRUD operations.

    Wraps SQLAlchemy async engine and session management.  All CRUD methods
    automatically scope queries to the supplied ``organization_id`` via the
    ``do_orm_execute`` event hook registered on the session factory.

    Args:
        database_url: Async-compatible database URL, e.g.
            ``postgresql+asyncpg://user:pass@host/db``.
        pool_size: Number of persistent connections to maintain in the pool.
        max_overflow: Extra connections allowed above ``pool_size`` under load.
        echo: When ``True``, all SQL statements are logged to stdout.
    """

    def __init__(
        self,
        database_url: str,
        pool_size: int = DATABASE_POOL_SIZE,
        max_overflow: int = DATABASE_POOL_MAX_OVERFLOW,
        echo: bool = DATABASE_ECHO,
    ) -> None:
        self.engine: AsyncEngine = create_engine(database_url, pool_size, max_overflow, echo)
        self.session_factory: async_sessionmaker[AsyncSession] = create_session_factory(self.engine)
        _register_tenant_filter(self.session_factory)

    def session(self, organization_id: str) -> AbstractAsyncContextManager[AsyncSession]:
        """Return a tenant-scoped async session context manager.

        Args:
            organization_id: The tenant organization identifier.

        Returns:
            An async context manager that yields a scoped AsyncSession.
        """
        return get_tenant_session(self.session_factory, organization_id)

    async def get(self, model: type[Base], record_id: uuid.UUID, organization_id: str) -> Base:
        """Retrieve a single record by primary key.

        Args:
            model: The SQLAlchemy model class to query.
            record_id: The UUID primary key of the record.
            organization_id: Tenant organization identifier used to scope the query.

        Returns:
            The matching model instance.

        Raises:
            RecordNotFoundException: If no record with ``record_id`` exists in the organization.
        """
        async with self.session(organization_id) as db_session:
            result = await db_session.get(model, record_id)
            if result is None:
                raise RecordNotFoundException(message=f"{model.__name__} with id {record_id} not found")
            return result

    async def get_many(
        self, model: type[Base], record_ids: list[uuid.UUID], organization_id: str
    ) -> list[Base]:
        """Retrieve multiple records by primary key.

        Args:
            model: The SQLAlchemy model class to query.
            record_ids: List of primary keys to retrieve.
            organization_id: Tenant organization identifier used to scope the query.

        Returns:
            A list of matching model instances (may be fewer than requested if some IDs don't exist).
        """
        async with self.session(organization_id) as db_session:
            stmt = select(model).where(model.id.in_(record_ids))
            result = await db_session.execute(stmt)
            return list(result.scalars().all())

    async def list(self, model: type[Base], organization_id: str, limit: int = 100, offset: int = 0) -> list[Base]:
        """List records with pagination.

        Args:
            model: The SQLAlchemy model class to query.
            organization_id: Tenant organization identifier used to scope the query.
            limit: Maximum number of records to return.
            offset: Number of records to skip before returning results.

        Returns:
            A list of model instances (may be empty).
        """
        async with self.session(organization_id) as db_session:
            stmt = select(model).limit(limit).offset(offset)
            result = await db_session.execute(stmt)
            return list(result.scalars().all())

    async def create(self, model: type[Base], data: dict, organization_id: str, created_by: str) -> Base:
        """Create a single record.

        Sets ``organization_id`` and ``created_by`` on the new record automatically.
        If the model includes ``AuditMixin``, ``modified_by`` is also set.

        Args:
            model: The SQLAlchemy model class to instantiate.
            data: Column values for the new record (must not include organization_id or audit fields).
            organization_id: Tenant organization identifier.
            created_by: Identity of the actor creating the record.

        Returns:
            The newly created and refreshed model instance.
        """
        async with self.session(organization_id) as db_session:
            record = model(**data, organization_id=organization_id, created_by=created_by)
            if hasattr(record, "modified_by"):
                record.modified_by = created_by
            db_session.add(record)
            await db_session.flush()
            await db_session.refresh(record)
            return record

    async def update(
        self, model: type[Base], record_id: uuid.UUID, data: dict, organization_id: str, modified_by: str
    ) -> Base:
        """Partially update a record by primary key.

        Only the keys present in ``data`` are updated; all other columns are
        left unchanged.  If the model includes ``AuditMixin``, ``modified_by``
        and ``modified_at`` are updated automatically.

        Args:
            model: The SQLAlchemy model class to update.
            record_id: The UUID primary key of the record to update.
            data: Mapping of column names to new values.
            organization_id: Tenant organization identifier.
            modified_by: Identity of the actor performing the update.

        Returns:
            The updated and refreshed model instance.

        Raises:
            RecordNotFoundException: If no record with ``record_id`` exists in the organization.
        """
        async with self.session(organization_id) as db_session:
            record = await db_session.get(model, record_id)
            if record is None:
                raise RecordNotFoundException(message=f"{model.__name__} with id {record_id} not found")
            for key, value in data.items():
                setattr(record, key, value)
            if hasattr(record, "modified_by"):
                record.modified_by = modified_by
            if hasattr(record, "modified_at"):
                record.modified_at = func.now()
            await db_session.flush()
            await db_session.refresh(record)
            return record

    async def delete(self, model: type[Base], record_id: uuid.UUID, organization_id: str, modified_by: str) -> Base:
        """Soft-delete a record by setting its status to ``'Archived'``.

        Unlike ``update``, this method does **not** refresh the record after
        flushing because the ``do_orm_execute`` tenant filter excludes
        ``Archived`` rows from SELECT queries, which would cause the refresh
        to fail.

        Args:
            model: The SQLAlchemy model class.
            record_id: The UUID primary key of the record to archive.
            organization_id: Tenant organization identifier.
            modified_by: Identity of the actor performing the deletion.

        Returns:
            The archived model instance (not refreshed from DB).

        Raises:
            RecordNotFoundException: If no record with ``record_id`` exists in the organization.
        """
        archived_value = getattr(model, "_archived_status", "Archived")
        async with self.session(organization_id) as db_session:
            record = await db_session.get(model, record_id)
            if record is None:
                raise RecordNotFoundException(message=f"{model.__name__} with id {record_id} not found")
            record.status = archived_value
            if hasattr(record, "modified_by"):
                record.modified_by = modified_by
            if hasattr(record, "modified_at"):
                record.modified_at = datetime.now(tz=timezone.utc).replace(tzinfo=None)
            await db_session.flush()
            # Expunge so the record can be serialized after the session closes.
            db_session.expunge(record)
            return record

    async def bulk_create(
        self, model: type[Base], items: list[dict], organization_id: str, created_by: str
    ) -> list[Base]:
        """Batch-insert multiple records in a single transaction.

        Args:
            model: The SQLAlchemy model class to instantiate.
            items: List of column-value dicts for each record to create.
            organization_id: Tenant organization identifier.
            created_by: Identity of the actor creating the records.

        Returns:
            A list of newly created and refreshed model instances in the same
            order as ``items``.
        """
        async with self.session(organization_id) as db_session:
            records = []
            for data in items:
                record = model(**data, organization_id=organization_id, created_by=created_by)
                if hasattr(record, "modified_by"):
                    record.modified_by = created_by
                records.append(record)
            db_session.add_all(records)
            await db_session.flush()
            for record in records:
                await db_session.refresh(record)
            return records

    async def bulk_update(
        self, model: type[Base], items: list[dict], organization_id: str, modified_by: str
    ) -> list[Base]:
        """Batch-update multiple records in a single transaction.

        Each dict in ``items`` must contain an ``'id'`` key identifying the
        record to update; all other keys are treated as column updates.

        Args:
            model: The SQLAlchemy model class to update.
            items: List of dicts, each containing ``'id'`` plus fields to update.
                The ``'id'`` key is consumed and removed from the update payload.
            organization_id: Tenant organization identifier.
            modified_by: Identity of the actor performing the updates.

        Returns:
            A list of updated and refreshed model instances in the same order
            as ``items``.

        Raises:
            RecordNotFoundException: If any record in ``items`` is not found in the organization.
        """
        async with self.session(organization_id) as db_session:
            records = []
            for data in items:
                record_id = data.pop("id")
                record = await db_session.get(model, record_id)
                if record is None:
                    raise RecordNotFoundException(message=f"{model.__name__} with id {record_id} not found")
                for key, value in data.items():
                    setattr(record, key, value)
                if hasattr(record, "modified_by"):
                    record.modified_by = modified_by
                if hasattr(record, "modified_at"):
                    record.modified_at = func.now()
                records.append(record)
            await db_session.flush()
            for record in records:
                await db_session.refresh(record)
            return records

    async def bulk_delete(
        self, model: type[Base], record_ids: list[uuid.UUID], organization_id: str, modified_by: str
    ) -> list[Base]:
        """Batch soft-delete records by setting their status to ``'Archived'``.

        Like ``delete``, this method does **not** refresh records after flushing
        because the ``do_orm_execute`` tenant filter would exclude them.

        Args:
            model: The SQLAlchemy model class.
            record_ids: List of UUID primary keys to archive.
            organization_id: Tenant organization identifier.
            modified_by: Identity of the actor performing the deletions.

        Returns:
            A list of archived model instances (not refreshed from DB).

        Raises:
            RecordNotFoundException: If any record in ``record_ids`` is not found in the organization.
        """
        archived_value = getattr(model, "_archived_status", "Archived")
        async with self.session(organization_id) as db_session:
            records = []
            now = datetime.now(tz=timezone.utc).replace(tzinfo=None)
            for record_id in record_ids:
                record = await db_session.get(model, record_id)
                if record is None:
                    raise RecordNotFoundException(message=f"{model.__name__} with id {record_id} not found")
                record.status = archived_value
                if hasattr(record, "modified_by"):
                    record.modified_by = modified_by
                if hasattr(record, "modified_at"):
                    record.modified_at = now
                records.append(record)
            await db_session.flush()
            for record in records:
                db_session.expunge(record)
            return records

    async def list_history(
        self, model: type[Base], organization_id: str, limit: int = 100, offset: int = 0,
        *, entity_ids: list[uuid.UUID] | None = None
    ) -> list[Base]:
        """List history records with pagination, ordered by most recent change first.

        Args:
            model: The SQLAlchemy history model class (must have ``changed_at``).
            organization_id: Tenant organization identifier used to scope the query.
            limit: Maximum number of records to return.
            offset: Number of records to skip before returning results.
            entity_ids: Optional list of entity IDs to filter by.

        Returns:
            A list of history model instances ordered by ``changed_at`` descending.
        """
        async with self.session(organization_id) as db_session:
            stmt = select(model).order_by(model.changed_at.desc())
            if entity_ids:
                stmt = stmt.where(model.id.in_(entity_ids))
            stmt = stmt.limit(limit).offset(offset)
            result = await db_session.execute(stmt)
            return list(result.scalars().all())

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
        """List history records for specific entities.

        Args:
            model: The SQLAlchemy history model class (must have ``id``, ``version``).
            entity_ids: List of entity UUIDs whose history to retrieve.
            organization_id: Tenant organization identifier used to scope the query.
            limit: Maximum number of records to return.
            offset: Number of records to skip before returning results.
            ascending: If ``True``, order by version ascending (oldest first).
                Defaults to ``False`` (newest first).

        Returns:
            A list of history model instances for the given entities.
        """
        async with self.session(organization_id) as db_session:
            order = model.version.asc() if ascending else model.version.desc()
            stmt = select(model).where(model.id.in_(entity_ids)).order_by(order).limit(limit).offset(offset)
            result = await db_session.execute(stmt)
            return list(result.scalars().all())

    async def close(self) -> None:
        """Dispose the engine and close all pooled connections.

        Call this during application shutdown to release database resources
        cleanly.
        """
        await self.engine.dispose()
