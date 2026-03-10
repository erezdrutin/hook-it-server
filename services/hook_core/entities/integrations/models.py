"""Models for the integrations feature module.

Defines:
- IntegrationStatus: enum used by both the SQLAlchemy and Pydantic layers.
- Integration: SQLAlchemy ORM model (table ``integration``).
- IntegrationCreate / IntegrationUpdate: Pydantic input models.
- IntegrationResponse: Pydantic output model.
"""

from __future__ import annotations

import enum
import uuid

from pydantic import Field
from sqlalchemy import Enum as SAEnum
from sqlalchemy import String, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from common.async_sqlalchemy_client.models import AuditMixin, Base, HistoryMixin, OrganizationMixin, SoftDeleteMixin
from common.core_entity.schema_mixins import (
    BaseEntityModel,
    BaseUpdateModel,
    HistoryResponseSchemaMixin,
    IdSchemaMixin,
    ModifiedAtSchemaMixin,
    ResponseSchemaMixin,
)

# ---------------------------------------------------------------------------
# Status enum
# ---------------------------------------------------------------------------


class IntegrationStatus(str, enum.Enum):
    """Lifecycle status for an integration record.

    ``Archived`` is the soft-delete sentinel written by
    :class:`~common.async_sqlalchemy_client.client.DatabaseClient` when
    :py:meth:`~common.async_sqlalchemy_client.client.DatabaseClient.delete`
    is called.
    """

    Active = "Active"
    Disabled = "Disabled"
    Archived = "Archived"
    Pending = "Pending"


# ---------------------------------------------------------------------------
# SQLAlchemy ORM model
# ---------------------------------------------------------------------------


class IntegrationColumns:
    """Non-PK, non-FK columns shared between Integration and IntegrationHistory."""

    provider_id: Mapped[str] = mapped_column(String(256), nullable=False, info={"changelog": "provider"})
    connection_id: Mapped[str | None] = mapped_column(String(256), nullable=True, info={"changelog": "connection"})
    status: Mapped[IntegrationStatus] = mapped_column(
        SAEnum(
            IntegrationStatus,
            name="integration_status",
            schema="public",
            values_callable=lambda obj: [e.value for e in obj],
            create_constraint=False,
            native_enum=True,
        ),
        default=IntegrationStatus.Active,
        server_default=IntegrationStatus.Active.value,
        nullable=False,
        info={"changelog": "status"},
    )
    # Named ``integration_metadata`` in Python to avoid shadowing the built-in
    # ``metadata`` attribute on all SQLAlchemy mapped classes.  Maps to the
    # ``metadata`` column in the database.
    integration_metadata: Mapped[dict | None] = mapped_column(
        "metadata", JSONB, nullable=True, info={"changelog": "metadata"}
    )


class Integration(Base, IntegrationColumns, OrganizationMixin, AuditMixin, SoftDeleteMixin):
    """ORM model for the ``integration`` table."""

    __tablename__ = "integration"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"), nullable=False
    )


class IntegrationHistory(HistoryMixin, Base, IntegrationColumns, OrganizationMixin, AuditMixin):
    """ORM model for the ``integration_history`` table."""

    __tablename__ = "integration_history"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------


class IntegrationSchema(BaseEntityModel):
    provider_id: str = Field(alias='ProviderId')
    connection_id: str | None = Field(default=None, alias='ConnectionId')
    status: IntegrationStatus = Field(default=IntegrationStatus.Active, alias='Status')
    integration_metadata: dict | None = Field(default=None, alias='IntegrationMetadata')


class IntegrationCreate(IntegrationSchema, ModifiedAtSchemaMixin):
    pass


class IntegrationUpdate(IdSchemaMixin, BaseUpdateModel, IntegrationSchema, ModifiedAtSchemaMixin):
    pass


class IntegrationResponse(IntegrationSchema, ResponseSchemaMixin):
    pass


class IntegrationHistoryResponse(IntegrationSchema, HistoryResponseSchemaMixin):
    pass
