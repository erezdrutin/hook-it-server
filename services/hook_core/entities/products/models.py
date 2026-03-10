"""Models for the products feature module.

Defines the ProductSource and ProductStatus enumerations, the SQLAlchemy ORM
model, and the Pydantic request/response models used throughout this slice.
"""

from __future__ import annotations

import enum
import uuid

from pydantic import Field
from sqlalchemy import Enum as SAEnum
from sqlalchemy import String, func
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


class ProductSource(str, enum.Enum):
    Manual = "Manual"
    Jamf = "Jamf"
    JumpCloud = "JumpCloud"
    Intune = "Intune"
    GoogleWorkspace = "Google Workspace"
    Wediggit = "Wediggit"


class ProductStatus(str, enum.Enum):
    Active = "Active"
    Inactive = "Inactive"
    Archived = "Archived"
    Pending = "Pending"


class ProductColumns:
    """Shared columns between Product and ProductHistory."""

    source: Mapped[ProductSource] = mapped_column(
        SAEnum(
            ProductSource,
            name="product_source",
            create_constraint=False,
            native_enum=True,
            values_callable=lambda obj: [e.value for e in obj],
        ),
        default=ProductSource.Manual,
        nullable=False,
        info={"changelog": "source"},
    )
    source_id: Mapped[str | None] = mapped_column(String(256), nullable=True)
    name: Mapped[str] = mapped_column(String(256), default="", nullable=False, info={"changelog": "name"})
    sku: Mapped[str] = mapped_column(String(256), default="", nullable=False, info={"changelog": "sku"})
    description: Mapped[str | None] = mapped_column(String(1024), nullable=True, info={"changelog": "description"})
    status: Mapped[ProductStatus] = mapped_column(
        SAEnum(
            ProductStatus,
            name="product_status",
            create_constraint=False,
            native_enum=True,
            values_callable=lambda obj: [e.value for e in obj],
        ),
        default=ProductStatus.Active,
        nullable=False,
        info={"changelog": "status"},
    )
    brand: Mapped[str | None] = mapped_column(String(256), nullable=True, info={"changelog": "brand"})
    tags: Mapped[list[str] | None] = mapped_column(ARRAY(String(256)), nullable=True, info={"changelog": "tags"})
    image_url: Mapped[str | None] = mapped_column(String(256), nullable=True)


class Product(Base, ProductColumns, OrganizationMixin, AuditMixin, SoftDeleteMixin):
    __tablename__ = "product"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())


class ProductHistory(HistoryMixin, Base, ProductColumns, OrganizationMixin, AuditMixin):
    __tablename__ = "product_history"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------


class ProductSchema(BaseEntityModel):
    source: ProductSource = Field(default=ProductSource.Manual, alias='Source')
    source_id: str | None = Field(default=None, alias='SourceId')
    name: str = Field(alias='Name')
    sku: str = Field(default="", alias='Sku')
    description: str | None = Field(default=None, alias='Description')
    status: ProductStatus = Field(default=ProductStatus.Active, alias='Status')
    brand: str | None = Field(default=None, alias='Brand')
    tags: list[str] | None = Field(default=None, alias='Tags')
    image_url: str | None = Field(default=None, alias='ImageUrl')


class ProductCreate(ProductSchema, ModifiedAtSchemaMixin):
    pass


class ProductUpdate(IdSchemaMixin, BaseUpdateModel, ProductSchema, ModifiedAtSchemaMixin):
    pass


class ProductResponse(ProductSchema, ResponseSchemaMixin):
    pass


class ProductHistoryResponse(ProductSchema, HistoryResponseSchemaMixin):
    pass
