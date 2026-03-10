"""Models for the events feature module.

Defines the EntityType and EventStatus enumerations, the SQLAlchemy ORM
model, and the Pydantic request/response models used throughout this slice.

Events are immutable audit records: they use CreateAuditMixin (no
modified_by/modified_at) and have no SoftDeleteMixin (records are permanent).
"""

from __future__ import annotations

import enum
import uuid

from pydantic import Field
from sqlalchemy import Enum as SAEnum
from sqlalchemy import String, func
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column

from common.async_sqlalchemy_client.models import Base, CreateAuditMixin, OrganizationMixin
from common.core_entity.schema_mixins import BaseEntityModel, CreatedSchemaMixin, IdSchemaMixin, OrganizationSchemaMixin


class EntityType(str, enum.Enum):
    Product = "Product"
    Asset = "Asset"
    User = "User"
    Supplier = "Supplier"
    Site = "Site"
    Location = "Location"
    Storage = "Storage"
    Shipment = "Shipment"
    Onboarding = "Onboarding"
    Offboarding = "Offboarding"
    Integration = "Integration"
    Task = "Task"
    License = "License"


class EventStatus(str, enum.Enum):
    Success = "Success"
    Error = "Error"
    Cancelled = "Cancelled"
    Pending = "Pending"


class Event(Base, OrganizationMixin, CreateAuditMixin):
    __tablename__ = "events"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    entity_type: Mapped[EntityType] = mapped_column(
        SAEnum(
            EntityType,
            name="entity_type",
            create_constraint=False,
            native_enum=True,
            values_callable=lambda obj: [e.value for e in obj],
        ),
        nullable=False,
    )
    entity_ids: Mapped[list[str] | None] = mapped_column(ARRAY(String(255)), nullable=True)
    status: Mapped[EventStatus] = mapped_column(
        SAEnum(
            EventStatus,
            name="event_status",
            create_constraint=False,
            native_enum=True,
            values_callable=lambda obj: [e.value for e in obj],
        ),
        default=EventStatus.Error,
        nullable=False,
    )


# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------


class EventSchema(BaseEntityModel):
    name: str = Field(alias='Name')
    description: str | None = Field(default=None, alias='Description')
    entity_type: EntityType = Field(alias='EntityType')
    entity_ids: list[str] | None = Field(default=None, alias='EntityIds')
    status: EventStatus = Field(default=EventStatus.Error, alias='Status')


class EventCreate(EventSchema):
    pass


class CreateResponseSchemaMixin(IdSchemaMixin, OrganizationSchemaMixin, CreatedSchemaMixin):
    """id + organization_id + created audit only."""

    pass


class EventResponse(EventSchema, CreateResponseSchemaMixin):
    pass


class BulkCreateEventsRequest(BaseEntityModel):
    items: list[EventCreate]
