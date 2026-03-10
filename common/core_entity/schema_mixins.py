import uuid
from datetime import datetime
from typing import Union, get_args, get_origin

from pydantic import BaseModel, Field
from pydantic._internal._model_construction import ModelMetaclass


class BaseEntityModel(BaseModel):
    """Base model for all entity schemas with common config."""

    model_config = {"from_attributes": True, "populate_by_name": True}


class ModifiedAtSchemaMixin(BaseModel):
    """Just modified_at — used in Create and Update schemas for deferred task scheduling."""

    modified_at: datetime | None = Field(default=None, alias='ModifiedAt')


class ModifiedSchemaMixin(ModifiedAtSchemaMixin):
    """modified_by + modified_at — used in Response schemas."""

    modified_by: str | None = Field(default=None, alias='ModifiedBy')


class CreatedSchemaMixin(BaseModel):
    """created_by + created_at — used in Response schemas."""

    created_by: str | None = Field(default=None, alias='CreatedBy')
    created_at: datetime | None = Field(default=None, alias='CreatedAt')


class AuditSchemaMixin(CreatedSchemaMixin, ModifiedSchemaMixin):
    """Full audit: created_by, created_at, modified_by, modified_at."""

    pass


class OrganizationSchemaMixin(BaseModel):
    organization_id: uuid.UUID = Field(alias='OrganizationId')


class IdSchemaMixin(BaseModel):
    id: uuid.UUID = Field(alias='Id')


class HistorySchemaMixin(BaseModel):
    history_id: int = Field(alias='HistoryId')
    version: int = Field(alias='Version')
    changed_at: datetime = Field(alias='ChangedAt')
    change_type: str = Field(alias='ChangeType')


def _collect_base_annotations(bases: tuple) -> dict:
    """Walk MRO of all bases and collect public field annotations."""
    annotations: dict = {}
    for base in reversed(bases):
        if base is BaseModel or not hasattr(base, "__annotations__"):
            continue
        for ancestor in reversed(base.__mro__):
            if ancestor is BaseModel or ancestor is object:
                continue
            for field_name, field_type in getattr(ancestor, "__annotations__", {}).items():
                if field_name.startswith("_"):
                    continue
                annotations[field_name] = field_type
    return annotations


def _is_already_optional(field_type: type) -> bool:
    """Check if a type annotation is already Optional (includes None)."""
    if isinstance(field_type, str):
        return "None" in field_type
    return get_origin(field_type) is Union and type(None) in get_args(field_type)


def _make_optional(annotations: dict, namespace: dict) -> dict:
    """Make all annotations optional with None default."""
    result: dict = {}
    for field_name, field_type in annotations.items():
        if _is_already_optional(field_type):
            result[field_name] = field_type
        elif isinstance(field_type, str):
            result[field_name] = f"{field_type} | None"
        else:
            result[field_name] = field_type | None
        if field_name not in namespace:
            namespace[field_name] = None
    return result


class _UpdateModelMeta(ModelMetaclass):
    """Metaclass that collects fields from all bases and makes them Optional with None default."""

    def __new__(mcs, name: str, bases: tuple, namespace: dict, **kwargs):
        if name == "BaseUpdateModel":
            return super().__new__(mcs, name, bases, namespace, **kwargs)

        all_annotations = _collect_base_annotations(bases)
        all_annotations.update(namespace.get("__annotations__", {}))
        namespace["__annotations__"] = _make_optional(all_annotations, namespace)
        return super().__new__(mcs, name, bases, namespace, **kwargs)


class BaseUpdateModel(BaseModel, metaclass=_UpdateModelMeta):
    """Inherit to make ALL fields optional (default None)."""

    pass


class ResponseSchemaMixin(IdSchemaMixin, OrganizationSchemaMixin, AuditSchemaMixin):
    """id + organization_id + full audit. Compose with entity schema for responses."""

    model_config = {"from_attributes": True, "populate_by_name": True}


class HistoryResponseSchemaMixin(ResponseSchemaMixin, HistorySchemaMixin):
    """Response fields + history fields."""

    pass
