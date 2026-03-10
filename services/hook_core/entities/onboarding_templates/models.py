from __future__ import annotations

import uuid
from enum import Enum

from pydantic import Field
from sqlalchemy import Enum as SAEnum
from sqlalchemy import String, text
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


class TemplateType(str, Enum):
    onboarding = "Onboarding"
    offboarding = "Offboarding"


class TemplateStatus(str, Enum):
    Active = "Active"
    Archived = "Archived"
    Pending = "Pending"


class TemplateColumns:
    name: Mapped[str] = mapped_column(String(256), nullable=False, info={"changelog": "name"})
    description: Mapped[str | None] = mapped_column(String(256), nullable=True, info={"changelog": "description"})
    template_type: Mapped[str] = mapped_column(
        SAEnum(
            TemplateType,
            native_enum=True,
            create_constraint=False,
            values_callable=lambda obj: [e.value for e in obj],
            name="templatetype",
        ),
        nullable=False,
        default=TemplateType.onboarding,
        info={"changelog": "template type"},
    )
    tags: Mapped[list[str] | None] = mapped_column(ARRAY(String(256)), nullable=True, info={"changelog": "tags"})
    items: Mapped[list[dict]] = mapped_column(
        ARRAY(JSONB), server_default=text("ARRAY[]::jsonb[]"), nullable=False, info={"changelog": "items"}
    )
    status: Mapped[str] = mapped_column(
        SAEnum(
            TemplateStatus,
            native_enum=True,
            create_constraint=False,
            values_callable=lambda obj: [e.value for e in obj],
            name="templatestatus",
        ),
        nullable=False,
        default=TemplateStatus.Active,
        info={"changelog": "status"},
    )


class Template(Base, TemplateColumns, OrganizationMixin, AuditMixin, SoftDeleteMixin):
    __tablename__ = "template"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )


class TemplateHistory(HistoryMixin, Base, TemplateColumns, OrganizationMixin, AuditMixin):
    __tablename__ = "template_history"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------


class TemplateSchema(BaseEntityModel):
    name: str = Field(alias='Name')
    description: str | None = Field(default=None, alias='Description')
    template_type: TemplateType = Field(default=TemplateType.onboarding, alias='TemplateType')
    tags: list[str] | None = Field(default=None, alias='Tags')
    items: list[dict] = Field(default=[], alias='Items')
    status: TemplateStatus = Field(default=TemplateStatus.Active, alias='Status')


class TemplateCreate(TemplateSchema, ModifiedAtSchemaMixin):
    pass


class TemplateUpdate(IdSchemaMixin, BaseUpdateModel, TemplateSchema, ModifiedAtSchemaMixin):
    pass


class TemplateResponse(TemplateSchema, ResponseSchemaMixin):
    pass


class TemplateHistoryResponse(TemplateSchema, HistoryResponseSchemaMixin):
    pass
