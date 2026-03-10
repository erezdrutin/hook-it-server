from __future__ import annotations

import enum
import uuid

from pydantic import Field
from sqlalchemy import Enum as SAEnum
from sqlalchemy import String, text
from sqlalchemy.dialects.postgresql import ARRAY, UUID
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


class SiteStatus(str, enum.Enum):
    Active = "Active"
    UnderConstruction = "UnderConstruction"
    Closed = "Closed"
    Archived = "Archived"
    Pending = "Pending"


class SiteColumns:
    name: Mapped[str] = mapped_column(String(256), nullable=False, info={"changelog": "name"})
    address: Mapped[str | None] = mapped_column(String(256), nullable=True, info={"changelog": "address"})
    country: Mapped[str | None] = mapped_column(String(256), nullable=True, info={"changelog": "country"})
    city: Mapped[str | None] = mapped_column(String(256), nullable=True, info={"changelog": "city"})
    status: Mapped[SiteStatus] = mapped_column(
        SAEnum(
            SiteStatus,
            name="site_status",
            values_callable=lambda obj: [e.value for e in obj],
            create_constraint=False,
            native_enum=True,
        ),
        nullable=False,
        server_default=SiteStatus.Active.value,
        info={"changelog": "status"},
    )
    tags: Mapped[list[str] | None] = mapped_column(ARRAY(String(256)), nullable=True, info={"changelog": "tags"})
    work_hours: Mapped[list[str]] = mapped_column(
        ARRAY(String(1024)), nullable=False, server_default=text("'{}'"), info={"changelog": "work hours"}
    )
    image_url: Mapped[str | None] = mapped_column(String(256), nullable=True)
    notes: Mapped[str | None] = mapped_column(String(1024), nullable=True, info={"changelog": "notes"})


class Site(Base, SiteColumns, OrganizationMixin, AuditMixin, SoftDeleteMixin):
    __tablename__ = "site"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"), nullable=False
    )


class SiteHistory(HistoryMixin, Base, SiteColumns, OrganizationMixin, AuditMixin):
    __tablename__ = "site_history"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------


class SiteSchema(BaseEntityModel):
    name: str = Field(alias='Name')
    address: str | None = Field(default=None, alias='Address')
    country: str | None = Field(default=None, alias='Country')
    city: str | None = Field(default=None, alias='City')
    status: SiteStatus = Field(default=SiteStatus.Active, alias='Status')
    tags: list[str] | None = Field(default=None, alias='Tags')
    work_hours: list[str] = Field(default=[], alias='WorkHours')
    image_url: str | None = Field(default=None, alias='ImageUrl')
    notes: str | None = Field(default=None, alias='Notes')


class SiteCreate(SiteSchema, ModifiedAtSchemaMixin):
    pass


class SiteUpdate(IdSchemaMixin, BaseUpdateModel, SiteSchema, ModifiedAtSchemaMixin):
    pass


class SiteResponse(SiteSchema, ResponseSchemaMixin):
    pass


class SiteHistoryResponse(SiteSchema, HistoryResponseSchemaMixin):
    pass
