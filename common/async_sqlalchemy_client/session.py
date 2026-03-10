from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import ORMExecuteState, Session

from common.async_sqlalchemy_client.consts import DATABASE_ECHO, DATABASE_POOL_MAX_OVERFLOW, DATABASE_POOL_SIZE
from common.async_sqlalchemy_client.models import OrganizationMixin, SoftDeleteMixin


class _TenantSession(Session):
    """Custom sync Session subclass used as the backing session for async sessions.

    This class exists solely so that the ``do_orm_execute`` event listener can be
    registered on a scoped class rather than on the global ``Session`` base or on
    the ``async_sessionmaker`` (which does not support ORM events directly).
    """


def create_engine(
    database_url: str,
    pool_size: int = DATABASE_POOL_SIZE,
    max_overflow: int = DATABASE_POOL_MAX_OVERFLOW,
    echo: bool = DATABASE_ECHO,
) -> AsyncEngine:
    """Create an async SQLAlchemy engine with connection pooling.

    Args:
        database_url: The async database connection URL (e.g. postgresql+asyncpg://...).
        pool_size: Number of connections to maintain in the pool.
        max_overflow: Maximum number of connections above pool_size.
        echo: Whether to log all SQL statements.

    Returns:
        A configured AsyncEngine instance.
    """
    return create_async_engine(
        database_url,
        pool_size=pool_size,
        max_overflow=max_overflow,
        echo=echo,
        connect_args={"statement_cache_size": 0},  # To avoid supabase's pooler issues
    )


def create_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """Create an async session factory bound to the given engine.

    Uses ``_TenantSession`` as the ``sync_session_class`` so that ORM-level
    event listeners (like ``do_orm_execute``) can be registered on a scoped
    class instead of the global ``Session`` base.

    Args:
        engine: The AsyncEngine to bind sessions to.

    Returns:
        An async_sessionmaker that produces AsyncSession instances.
    """
    return async_sessionmaker(bind=engine, expire_on_commit=False, sync_session_class=_TenantSession)


_tenant_filter_registered = False


def _register_tenant_filter(session_factory: async_sessionmaker[AsyncSession]) -> None:
    """Register the do_orm_execute event listener for tenant-scoped queries.

    The listener reads organization_id from session.info and applies:
    - organization_id filter for models that include OrganizationMixin.
    - status != 'Archived' filter for models that include SoftDeleteMixin.

    The event is registered on the ``_TenantSession`` class (the sync session
    backing async sessions) because ``async_sessionmaker`` does not support
    ORM events directly.  The listener is registered at most once to avoid
    duplicate filtering when multiple ``DatabaseClient`` instances are created.

    Args:
        session_factory: The session factory (used for reference; the event is
            registered on ``_TenantSession``).
    """
    global _tenant_filter_registered
    if _tenant_filter_registered:
        return
    _tenant_filter_registered = True

    @event.listens_for(_TenantSession, "do_orm_execute")
    def _apply_tenant_filter(orm_execute_state: ORMExecuteState) -> None:
        organization_id: str | None = orm_execute_state.session.info.get("organization_id")
        if organization_id is None:
            return

        if not (orm_execute_state.is_select or orm_execute_state.is_update or orm_execute_state.is_delete):
            return

        mapper = orm_execute_state.bind_arguments.get("mapper")
        if mapper is None:
            return

        entity = mapper.entity

        stmt = orm_execute_state.statement

        if issubclass(entity, OrganizationMixin):
            stmt = stmt.where(entity.organization_id == organization_id)

        if issubclass(entity, SoftDeleteMixin):
            archived_value = getattr(entity, "_archived_status", "Archived")
            stmt = stmt.where(entity.status != archived_value)

        orm_execute_state.statement = stmt


@asynccontextmanager
async def get_tenant_session(
    session_factory: async_sessionmaker[AsyncSession], organization_id: str
) -> AsyncGenerator[AsyncSession, None]:
    """Async context manager that yields a tenant-scoped database session.

    Creates a session with the organization_id stored in session.info so the
    do_orm_execute event listener can apply tenant filters automatically.
    Commits on success and rolls back on any exception.

    Args:
        session_factory: The session factory used to create sessions.
        organization_id: The tenant organization identifier to scope all queries to.

    Yields:
        An AsyncSession scoped to the given organization.
    """
    async with session_factory(info={"organization_id": organization_id}) as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
