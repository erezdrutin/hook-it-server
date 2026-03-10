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


class AccountSource(str, enum.Enum):
    Manual = "Manual"
    Jamf = "Jamf"
    JumpCloud = "JumpCloud"
    GoogleWorkspace = "Google Workspace"
    MicrosoftEntra = "Microsoft Entra ID (Azure AD)"
    Okta = "Okta"


class AccountStatus(str, enum.Enum):
    Active = "Active"
    Disabled = "Disabled"
    Archived = "Archived"
    Pending = "Pending"


class AccountColumns:
    """Shared columns between Account and AccountHistory."""

    source: Mapped[AccountSource] = mapped_column(
        SAEnum(
            AccountSource,
            name="account_source",
            create_constraint=False,
            native_enum=True,
            values_callable=lambda obj: [e.value for e in obj],
        ),
        nullable=False,
        server_default="Manual",
        info={"changelog": "source"},
    )
    source_id: Mapped[str | None] = mapped_column(String(256), nullable=True)
    status: Mapped[AccountStatus] = mapped_column(
        SAEnum(
            AccountStatus,
            name="account_status",
            create_constraint=False,
            native_enum=True,
            values_callable=lambda obj: [e.value for e in obj],
        ),
        nullable=False,
        info={"changelog": "status"},
    )
    full_name: Mapped[str | None] = mapped_column(String(256), nullable=True, info={"changelog": "name"})
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True, info={"changelog": "phone"})
    email: Mapped[str | None] = mapped_column(String(256), nullable=True, info={"changelog": "email"})
    tags: Mapped[list[str] | None] = mapped_column(ARRAY(String(256)), nullable=True, info={"changelog": "tags"})
    department: Mapped[str | None] = mapped_column(String(256), nullable=True, info={"changelog": "department"})
    image_url: Mapped[str | None] = mapped_column(String(256), nullable=True)


class Account(Base, AccountColumns, OrganizationMixin, AuditMixin, SoftDeleteMixin):
    __tablename__ = "account"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())


class AccountHistory(HistoryMixin, Base, AccountColumns, OrganizationMixin, AuditMixin):
    __tablename__ = "account_history"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------


class AccountSchema(BaseEntityModel):
    source: AccountSource | None = Field(default=AccountSource.Manual, alias="Source")
    source_id: str | None = Field(default=None, alias="SourceId")
    status: AccountStatus | None = Field(default=AccountStatus.Active, alias="Status")
    full_name: str | None = Field(default=None, alias="FullName")
    phone: str | None = Field(default=None, alias="Phone")
    email: str | None = Field(default=None, alias="Email")
    tags: list[str] | None = Field(default=None, alias="Tags")
    department: str | None = Field(default=None, alias="Department")
    image_url: str | None = Field(default=None, alias="ImageUrl")


class AccountCreate(AccountSchema, ModifiedAtSchemaMixin):
    pass


class AccountUpdate(IdSchemaMixin, BaseUpdateModel, AccountSchema, ModifiedAtSchemaMixin):
    pass


class AccountResponse(AccountSchema, ResponseSchemaMixin):
    pass


class AccountHistoryResponse(AccountSchema, HistoryResponseSchemaMixin):
    pass
