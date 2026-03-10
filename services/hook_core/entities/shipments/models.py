"""Shipment domain models: SQLAlchemy ORM and Pydantic request/response schemas."""

from __future__ import annotations

import enum
import uuid
from datetime import datetime

import sqlalchemy as sa
from pydantic import Field
from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column

from common.async_sqlalchemy_client.models import AuditMixin, Base, HistoryMixin, OrganizationMixin, SoftDeleteMixin
from common.core_entity.changelog import FieldMeta, FieldType
from common.core_entity.schema_mixins import (
    BaseEntityModel,
    BaseUpdateModel,
    HistoryResponseSchemaMixin,
    IdSchemaMixin,
    ModifiedAtSchemaMixin,
    ResponseSchemaMixin,
)

# ---------------------------------------------------------------------------
# Enum
# ---------------------------------------------------------------------------


class ShipmentStatus(str, enum.Enum):
    Active = "Active"
    Archived = "Archived"
    Pending = "Pending"


# ---------------------------------------------------------------------------
# Shared column mixin
# ---------------------------------------------------------------------------


class ShipmentColumns:
    shipment_number: Mapped[str] = mapped_column(
        String(256),
        nullable=False,
        server_default=sa.text("gen_random_uuid()::text"),
        info={"changelog": "shipment number"},
    )
    date: Mapped[datetime] = mapped_column(DateTime, nullable=False, info={"changelog": "date"})
    image_url: Mapped[str | None] = mapped_column(String(256), nullable=True)
    notes: Mapped[str | None] = mapped_column(String(1024), nullable=True, info={"changelog": "notes"})
    tags: Mapped[list[str] | None] = mapped_column(ARRAY(String(256)), nullable=True, info={"changelog": "tags"})
    status: Mapped[ShipmentStatus] = mapped_column(
        SAEnum(
            ShipmentStatus,
            name="shipmentstatus",
            values_callable=lambda obj: [e.value for e in obj],
            create_constraint=False,
            native_enum=True,
        ),
        nullable=False,
        default=ShipmentStatus.Active,
        server_default=ShipmentStatus.Active.value,
        info={"changelog": "status"},
    )


# ---------------------------------------------------------------------------
# SQLAlchemy ORM model
# ---------------------------------------------------------------------------


class Shipment(Base, ShipmentColumns, OrganizationMixin, AuditMixin, SoftDeleteMixin):
    """ORM representation of the ``shipment`` table."""

    __tablename__ = "shipment"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    site_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("site.id"), nullable=False)
    supplier_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("supplier.id"), nullable=False)
    receiver_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("account.id"), nullable=True)


class ShipmentHistory(HistoryMixin, Base, ShipmentColumns, OrganizationMixin, AuditMixin):
    """ORM representation of the ``shipment_history`` table."""

    __tablename__ = "shipment_history"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    site_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, info={"changelog": "site"})
    supplier_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, info={"changelog": "supplier"})
    receiver_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
        info={"changelog": FieldMeta(field_type=FieldType.ENTITY_REF, label="received by", entity="account")},
    )


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------


class ShipmentSchema(BaseEntityModel):
    date: datetime = Field(alias='Date')
    site_id: uuid.UUID = Field(alias='SiteId')
    supplier_id: uuid.UUID = Field(alias='SupplierId')
    receiver_id: uuid.UUID | None = Field(default=None, alias='ReceiverId')
    image_url: str | None = Field(default=None, alias='ImageUrl')
    notes: str | None = Field(default=None, alias='Notes')
    tags: list[str] | None = Field(default=None, alias='Tags')
    shipment_number: str | None = Field(default=None, alias='ShipmentNumber')
    status: ShipmentStatus = Field(default=ShipmentStatus.Active, alias='Status')


class ShipmentCreate(ShipmentSchema, ModifiedAtSchemaMixin):
    pass


class ShipmentUpdate(IdSchemaMixin, BaseUpdateModel, ShipmentSchema, ModifiedAtSchemaMixin):
    pass


class ShipmentResponse(ShipmentSchema, ResponseSchemaMixin):
    pass


class ShipmentHistoryResponse(ShipmentSchema, HistoryResponseSchemaMixin):
    pass
