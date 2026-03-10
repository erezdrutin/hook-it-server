from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum

from pydantic import Field
from sqlalchemy import DateTime, Float, ForeignKey, String, text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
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


class AssetSource(str, Enum):
    Manual = "Manual"
    Jamf = "Jamf"
    JumpCloud = "JumpCloud"
    Intune = "Intune"
    Wediggit = "Wediggit"


class AssetStatus(str, Enum):
    Storage = "Storage"
    Office = "Office"
    Custody = "Custody"
    Disposed = "Disposed"
    Pending = "Pending"
    Maintenance = "Maintenance"
    Archived = "Archived"


class AssetColumns:
    """Shared columns between Asset and AssetHistory (excludes id and FK columns)."""

    source: Mapped[str] = mapped_column(
        SAEnum(
            AssetSource,
            native_enum=True,
            create_constraint=False,
            name="assetsource",
            values_callable=lambda obj: [e.value for e in obj],
        ),
        nullable=False,
        default=AssetSource.Manual,
        info={"changelog": "source"},
    )
    source_id: Mapped[str | None] = mapped_column(String(256), nullable=True)
    serial: Mapped[str | None] = mapped_column(String(256), nullable=True, info={"changelog": "serial"})
    cost: Mapped[float | None] = mapped_column(Float, nullable=True, info={"changelog": "cost"})
    tags: Mapped[list[str] | None] = mapped_column(ARRAY(String(256)), nullable=True, info={"changelog": "tags"})
    status: Mapped[str] = mapped_column(
        SAEnum(
            AssetStatus,
            native_enum=True,
            create_constraint=False,
            name="assetstatus",
            values_callable=lambda obj: [e.value for e in obj],
        ),
        nullable=False,
        default=AssetStatus.Storage,
        info={"changelog": "status"},
    )
    checkin_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, info={"changelog": "check-in date"})
    checkout_date: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True, info={"changelog": "check-out date"}
    )
    image_url: Mapped[str | None] = mapped_column(String(256), nullable=True)
    warranties: Mapped[dict | None] = mapped_column(
        JSONB, server_default=text("'[]'::jsonb"), nullable=True, info={"changelog": "warranties"}
    )


class Asset(Base, AssetColumns, OrganizationMixin, AuditMixin, SoftDeleteMixin):
    __tablename__ = "asset"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    product_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("product.id"), nullable=False)
    supplier_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("supplier.id"), nullable=False)
    shipment_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("shipment.id"), nullable=False)
    site_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("site.id"), nullable=True)
    location_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("location.id"), nullable=True)
    storage_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("storage.id"), nullable=True)
    account_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("account.id"), nullable=True)


class AssetHistory(HistoryMixin, Base, AssetColumns, OrganizationMixin, AuditMixin):
    __tablename__ = "asset_history"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    product_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, info={"changelog": "product"})
    supplier_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, info={"changelog": "supplier"})
    shipment_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, info={"changelog": "shipment"})
    site_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True, info={"changelog": "site"})
    location_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True, info={"changelog": "location"}
    )
    storage_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True, info={"changelog": "storage"}
    )
    account_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True, info={"changelog": "assigned to"}
    )


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------


class AssetSchema(BaseEntityModel):
    product_id: uuid.UUID = Field(alias='ProductId')
    supplier_id: uuid.UUID = Field(alias='SupplierId')
    shipment_id: uuid.UUID = Field(alias='ShipmentId')
    site_id: uuid.UUID | None = Field(default=None, alias='SiteId')
    location_id: uuid.UUID | None = Field(default=None, alias='LocationId')
    storage_id: uuid.UUID | None = Field(default=None, alias='StorageId')
    account_id: uuid.UUID | None = Field(default=None, alias='AccountId')
    source: AssetSource = Field(default=AssetSource.Manual, alias='Source')
    source_id: str | None = Field(default=None, alias='SourceId')
    serial: str | None = Field(default=None, alias='Serial')
    cost: float | None = Field(default=None, alias='Cost')
    tags: list[str] | None = Field(default=None, alias='Tags')
    status: AssetStatus = Field(default=AssetStatus.Storage, alias='Status')
    checkin_date: datetime | None = Field(default=None, alias='CheckinDate')
    checkout_date: datetime | None = Field(default=None, alias='CheckoutDate')
    image_url: str | None = Field(default=None, alias='ImageUrl')
    warranties: list | None = Field(default=None, alias='Warranties')


class AssetCreate(AssetSchema, ModifiedAtSchemaMixin):
    pass


class AssetUpdate(IdSchemaMixin, BaseUpdateModel, AssetSchema, ModifiedAtSchemaMixin):
    pass


class AssetResponse(AssetSchema, ResponseSchemaMixin):
    pass




class AssetHistoryResponse(AssetSchema, HistoryResponseSchemaMixin):
    pass
