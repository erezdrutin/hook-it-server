"""Models for the tasks feature module.

Defines the SQLAlchemy ORM model and the Pydantic request/response models
used throughout this slice.
"""

from __future__ import annotations

import uuid

from pydantic import Field
from sqlalchemy import Enum as SAEnum
from sqlalchemy import String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from common.async_sqlalchemy_client.models import AuditMixin, Base, HistoryMixin, OrganizationMixin, SoftDeleteMixin
from common.core_entity.enums import TaskOperation, TaskRecurrence, TaskStatus, TaskType
from common.core_entity.schema_mixins import (
    BaseEntityModel,
    BaseUpdateModel,
    HistoryResponseSchemaMixin,
    IdSchemaMixin,
    ModifiedAtSchemaMixin,
    ResponseSchemaMixin,
)


class TaskColumns:
    task_type: Mapped[TaskType] = mapped_column(
        SAEnum(
            TaskType,
            name="task_type",
            create_constraint=False,
            native_enum=True,
            values_callable=lambda obj: [e.value for e in obj],
        ),
        nullable=False,
        info={"changelog": "task type"},
    )
    operation: Mapped[TaskOperation] = mapped_column(
        SAEnum(
            TaskOperation,
            name="task_operation",
            create_constraint=False,
            native_enum=True,
            values_callable=lambda obj: [e.value for e in obj],
        ),
        nullable=False,
        info={"changelog": "operation"},
    )
    recurrence: Mapped[TaskRecurrence] = mapped_column(
        SAEnum(
            TaskRecurrence,
            name="task_recurrence",
            create_constraint=False,
            native_enum=True,
            values_callable=lambda obj: [e.value for e in obj],
        ),
        nullable=False,
        info={"changelog": "recurrence"},
    )
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False, info={"changelog": "payload"})
    schedule: Mapped[str] = mapped_column(String(64), nullable=False, info={"changelog": "schedule"})
    status: Mapped[TaskStatus] = mapped_column(
        SAEnum(
            TaskStatus,
            name="task_status",
            create_constraint=False,
            native_enum=True,
            values_callable=lambda obj: [e.value for e in obj],
        ),
        nullable=False,
        default=TaskStatus.PENDING,
        info={"changelog": "status"},
    )


class Task(Base, TaskColumns, OrganizationMixin, AuditMixin, SoftDeleteMixin):
    __tablename__ = "task"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())


class TaskHistory(HistoryMixin, Base, TaskColumns, OrganizationMixin, AuditMixin):
    __tablename__ = "task_history"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------


class TaskSchema(BaseEntityModel):
    task_type: TaskType = Field(alias="TaskType")
    operation: TaskOperation = Field(alias="Operation")
    recurrence: TaskRecurrence = Field(alias="Recurrence")
    payload: dict = Field(alias="Payload")
    schedule: str = Field(alias="Schedule")
    status: TaskStatus = Field(default=TaskStatus.PENDING, alias="Status")


class TaskCreate(TaskSchema, ModifiedAtSchemaMixin):
    pass


class TaskUpdate(IdSchemaMixin, BaseUpdateModel, TaskSchema, ModifiedAtSchemaMixin):
    pass


class TaskResponse(TaskSchema, ResponseSchemaMixin):
    pass


class TaskHistoryResponse(TaskSchema, HistoryResponseSchemaMixin):
    pass
