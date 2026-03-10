import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class OrganizationMixin:
    """Adds organization_id column with FK and index for multi-tenant filtering."""

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.id"), nullable=False, index=True
    )


class CreateAuditMixin:
    """Adds created_by and created_at columns only."""

    created_by: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class AuditMixin(CreateAuditMixin):
    """Adds full audit columns: created_by, created_at, modified_by, modified_at."""

    modified_by: Mapped[str] = mapped_column(String(64), nullable=False)
    modified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class SoftDeleteMixin:
    """Marker mixin. Tables using this have their status field set to the
    archived value on delete instead of being removed.

    The actual status column is defined per-entity with its own enum. This
    mixin is used by ``DatabaseClient`` to detect soft-delete behavior.

    Subclasses may override ``_archived_status`` if their enum uses a
    different value for the archived state (e.g. ``"archived"`` or
    ``"ARCHIVED"`` instead of the default ``"Archived"``).
    """

    _archived_status: str = "Archived"


class HistoryMixin:
    """Mixin for temporal history tables.

    Adds the four metadata columns that every ``<table>_history`` table
    carries on top of the original entity columns:

    - ``history_id`` – surrogate serial primary key for the history row.
    - ``version`` – monotonically incrementing integer per original entity ``id``.
    - ``changed_at`` – timestamp recorded when the trigger fires.
    - ``change_type`` – one of ``INSERT``, ``UPDATE``, or ``DELETE``.
    """

    history_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    change_type: Mapped[str] = mapped_column(String(10), nullable=False)
