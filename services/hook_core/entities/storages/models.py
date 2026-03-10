from __future__ import annotations

import uuid  # noqa: TC003
from enum import Enum

from pydantic import Field
from sqlalchemy import ARRAY, ForeignKey, String, text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID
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


class StorageStatus(str, Enum):
    Active = "Active"
    UnderConstruction = "UnderConstruction"
    Closed = "Closed"
    Archived = "Archived"
    Pending = "Pending"


class StorageColumns:
    name: Mapped[str] = mapped_column(String(256), nullable=False, info={"changelog": "name"})
    address: Mapped[str | None] = mapped_column(String(256), nullable=True, info={"changelog": "address"})
    status: Mapped[StorageStatus] = mapped_column(
        SAEnum(
            StorageStatus,
            name="storage_status",
            values_callable=lambda obj: [e.value for e in obj],
            create_constraint=False,
        ),
        default=StorageStatus.Active,
        server_default="Active",
        nullable=False,
        info={"changelog": "status"},
    )
    tags: Mapped[list[str] | None] = mapped_column(ARRAY(String(256)), nullable=True, info={"changelog": "tags"})
    image_url: Mapped[str | None] = mapped_column(String(256), nullable=True)
    notes: Mapped[str | None] = mapped_column(String(1024), nullable=True, info={"changelog": "notes"})


class Storage(Base, StorageColumns, OrganizationMixin, AuditMixin, SoftDeleteMixin):
    __tablename__ = "storage"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    site_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("site.id"), nullable=False)


class StorageHistory(HistoryMixin, Base, StorageColumns, OrganizationMixin, AuditMixin):
    __tablename__ = "storage_history"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    site_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, info={"changelog": "site"})


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------


class StorageSchema(BaseEntityModel):
    site_id: uuid.UUID = Field(alias='SiteId')
    name: str = Field(alias='Name')
    address: str | None = Field(default=None, alias='Address')
    status: StorageStatus = Field(default=StorageStatus.Active, alias='Status')
    tags: list[str] | None = Field(default=None, alias='Tags')
    image_url: str | None = Field(default=None, alias='ImageUrl')
    notes: str | None = Field(default=None, alias='Notes')


class StorageCreate(StorageSchema, ModifiedAtSchemaMixin):
    pass


class StorageUpdate(IdSchemaMixin, BaseUpdateModel, StorageSchema, ModifiedAtSchemaMixin):
    pass



class StorageResponse(StorageSchema, ResponseSchemaMixin):
    pass


class StorageHistoryResponse(StorageSchema, HistoryResponseSchemaMixin):
    pass
