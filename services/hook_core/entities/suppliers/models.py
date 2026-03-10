from __future__ import annotations

import uuid
from enum import Enum

from pydantic import Field
from sqlalchemy import Enum as SAEnum
from sqlalchemy import String, func, text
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


class SupplierStatus(str, Enum):
    Active = "Active"
    Inactive = "Inactive"
    Archived = "Archived"
    Pending = "Pending"


class SupplierColumns:
    """Shared columns between Supplier and SupplierHistory."""

    name: Mapped[str] = mapped_column(String(256), nullable=False, info={"changelog": "name"})
    address: Mapped[str | None] = mapped_column(String(256), nullable=True, info={"changelog": "address"})
    country: Mapped[str | None] = mapped_column(String(256), nullable=True, info={"changelog": "country"})
    notes: Mapped[str | None] = mapped_column(String(1024), nullable=True, info={"changelog": "notes"})
    status: Mapped[str] = mapped_column(
        SAEnum("Active", "Inactive", "Archived", name="supplier_status"),
        nullable=False,
        default=SupplierStatus.Active.value,
        info={"changelog": "status"},
    )
    tags: Mapped[list[str] | None] = mapped_column(ARRAY(String(256)), nullable=True, info={"changelog": "tags"})
    work_hours: Mapped[list[str]] = mapped_column(
        ARRAY(String(1024)), nullable=False, server_default=text("'{}'"), info={"changelog": "work hours"}
    )
    image_url: Mapped[str | None] = mapped_column(String(256), nullable=True)
    contacts: Mapped[list | None] = mapped_column(
        JSONB, nullable=True, server_default=text("'[]'::jsonb"), info={"changelog": "contacts"}
    )


class Supplier(Base, SupplierColumns, OrganizationMixin, AuditMixin, SoftDeleteMixin):
    __tablename__ = "supplier"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())


class SupplierHistory(HistoryMixin, Base, SupplierColumns, OrganizationMixin, AuditMixin):
    __tablename__ = "supplier_history"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------


class SupplierSchema(BaseEntityModel):
    source: str | None = Field(default=None, alias='Source')
    name: str = Field(alias='Name')
    status: SupplierStatus = Field(default=SupplierStatus.Active, alias='Status')
    phone: str | None = Field(default=None, alias='Phone')
    email: str | None = Field(default=None, alias='Email')
    address: str | None = Field(default=None, alias='Address')
    country: str | None = Field(default=None, alias='Country')
    work_hours: list[str] = Field(default=[], alias='WorkHours')
    tags: list[str] | None = Field(default=None, alias='Tags')
    notes: str | None = Field(default=None, alias='Notes')
    image_url: str | None = Field(default=None, alias='ImageUrl')
    contacts: list[dict] | None = Field(default=None, alias='Contacts')


class SupplierCreate(SupplierSchema, ModifiedAtSchemaMixin):
    pass


class SupplierUpdate(IdSchemaMixin, BaseUpdateModel, SupplierSchema, ModifiedAtSchemaMixin):
    pass


class SupplierResponse(SupplierSchema, ResponseSchemaMixin):
    pass


class SupplierHistoryResponse(SupplierSchema, HistoryResponseSchemaMixin):
    pass
