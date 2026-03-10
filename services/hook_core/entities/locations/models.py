from __future__ import annotations

import uuid
from enum import Enum

from pydantic import Field
from sqlalchemy import ARRAY, ForeignKey, String
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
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


class LocationStatus(str, Enum):
    Active = "Active"
    UnderConstruction = "UnderConstruction"
    Closed = "Closed"
    Archived = "Archived"
    Pending = "Pending"


class LocationColumns:
    name: Mapped[str] = mapped_column(String(256), nullable=False, info={"changelog": "name"})
    address: Mapped[str | None] = mapped_column(String(256), nullable=True, info={"changelog": "address"})
    status: Mapped[LocationStatus] = mapped_column(
        SAEnum(
            LocationStatus,
            name="location_status",
            values_callable=lambda obj: [e.value for e in obj],
            create_constraint=False,
            native_enum=True,
        ),
        nullable=False,
        default=LocationStatus.Active,
        info={"changelog": "status"},
    )
    tags: Mapped[list[str] | None] = mapped_column(ARRAY(String(256)), nullable=True, info={"changelog": "tags"})
    image_url: Mapped[str | None] = mapped_column(String(256), nullable=True)
    notes: Mapped[str | None] = mapped_column(String(1024), nullable=True, info={"changelog": "notes"})


class Location(Base, LocationColumns, OrganizationMixin, AuditMixin, SoftDeleteMixin):
    __tablename__ = "location"

    id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    site_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("site.id"), nullable=False)


class LocationHistory(HistoryMixin, Base, LocationColumns, OrganizationMixin, AuditMixin):
    __tablename__ = "location_history"

    id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    site_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False, info={"changelog": "site"})


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------


class LocationSchema(BaseEntityModel):
    site_id: uuid.UUID = Field(alias='SiteId')
    name: str = Field(alias='Name')
    address: str | None = Field(default=None, alias='Address')
    status: LocationStatus = Field(default=LocationStatus.Active, alias='Status')
    tags: list[str] | None = Field(default=None, alias='Tags')
    image_url: str | None = Field(default=None, alias='ImageUrl')
    notes: str | None = Field(default=None, alias='Notes')


class LocationCreate(LocationSchema, ModifiedAtSchemaMixin):
    pass


class LocationUpdate(IdSchemaMixin, BaseUpdateModel, LocationSchema, ModifiedAtSchemaMixin):
    pass



class LocationResponse(LocationSchema, ResponseSchemaMixin):
    pass


class LocationHistoryResponse(LocationSchema, HistoryResponseSchemaMixin):
    pass
