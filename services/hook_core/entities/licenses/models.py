from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum

from pydantic import Field
from sqlalchemy import DateTime, ForeignKey, String, text
from sqlalchemy import Enum as SAEnum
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


class LicenseSource(str, Enum):
    Manual = "Manual"
    Jamf = "Jamf"
    JumpCloud = "JumpCloud"
    GoogleWorkspace = "Google Workspace"
    MicrosoftEntra = "Microsoft Entra ID (Azure AD)"
    Okta = "Okta"


class LicenseStatus(str, Enum):
    Active = "Active"
    Deleted = "Deleted"
    Archived = "Archived"
    Pending = "Pending"


class LicenseColumns:
    source: Mapped[LicenseSource] = mapped_column(
        SAEnum(
            LicenseSource,
            native_enum=True,
            create_constraint=False,
            name="license_source",
            values_callable=lambda obj: [e.value for e in obj],
        ),
        nullable=False,
        server_default="Manual",
        info={"changelog": "source"},
    )
    status: Mapped[LicenseStatus] = mapped_column(
        SAEnum(
            LicenseStatus,
            native_enum=True,
            create_constraint=False,
            name="license_status",
            values_callable=lambda obj: [e.value for e in obj],
        ),
        nullable=False,
        server_default="Active",
        info={"changelog": "status"},
    )
    renewal_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, info={"changelog": "renewal date"})
    tags: Mapped[list[str] | None] = mapped_column(ARRAY(String(256)), nullable=True, info={"changelog": "tags"})


class License(Base, LicenseColumns, OrganizationMixin, AuditMixin, SoftDeleteMixin):
    __tablename__ = "license"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"), nullable=False
    )
    product_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("product.id"), nullable=False)
    account_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("account.id"), nullable=True)


class LicenseHistory(HistoryMixin, Base, LicenseColumns, OrganizationMixin, AuditMixin):
    __tablename__ = "license_history"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    product_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, info={"changelog": "product"})
    account_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True, info={"changelog": "assigned to"}
    )


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------


class LicenseSchema(BaseEntityModel):
    product_id: uuid.UUID = Field(alias='ProductId')
    account_id: uuid.UUID | None = Field(default=None, alias='AccountId')
    source: LicenseSource = Field(default=LicenseSource.Manual, alias='Source')
    status: LicenseStatus = Field(default=LicenseStatus.Active, alias='Status')
    renewal_date: datetime | None = Field(default=None, alias='RenewalDate')
    tags: list[str] | None = Field(default=None, alias='Tags')


class LicenseCreate(LicenseSchema, ModifiedAtSchemaMixin):
    pass


class LicenseUpdate(IdSchemaMixin, BaseUpdateModel, LicenseSchema, ModifiedAtSchemaMixin):
    pass


class LicenseResponse(LicenseSchema, ResponseSchemaMixin):
    pass


class LicenseHistoryResponse(LicenseSchema, HistoryResponseSchemaMixin):
    pass
