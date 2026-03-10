from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel


class FieldType(str, Enum):
    """Supported field types for changelog diff computation."""

    PLAIN = "plain"
    ENTITY_REF = "entity_ref"
    ENUM = "enum"
    DATE = "date"
    ARRAY = "array"
    JSONB = "jsonb"


@dataclass(frozen=True)
class FieldMeta:
    """Declarative metadata for a single tracked field.

    Attributes:
        field_type: The semantic type of the field (plain text, entity reference, enum, etc.).
        label: Human-readable label used when generating summary text (e.g. "assigned to", "status").
        entity: Entity name for ``entity_ref`` fields (e.g. "account", "site"). Ignored for other types.
        enum_name: Display name of the enum for ``enum`` fields (e.g. "AssetStatus"). Ignored for other types.
    """

    field_type: FieldType
    label: str
    entity: str = ""
    enum_name: str = ""


@dataclass(frozen=True)
class FieldDiff:
    """A single field-level change between two consecutive history versions.

    Attributes:
        field: The field name as it appears on the ORM model (e.g. "account_id").
        old_value: The previous value (``None`` if the field was not set).
        new_value: The current value (``None`` if the field was cleared).
        meta: The ``FieldMeta`` describing how this field should be rendered.
    """

    field: str
    old_value: Any
    new_value: Any
    meta: FieldMeta


@dataclass(frozen=True)
class VersionSummary:
    """A human-readable summary of a single history version.

    Attributes:
        version: The history version number (1 = first snapshot).
        changed_at: When the change was recorded.
        change_type: One of ``INSERT``, ``UPDATE``, ``DELETE``.
        modified_by: The user who made the change (from audit mixin).
        summary: Pre-built template string with injectable tokens
            (e.g. ``"Assigned to {{account:abc}}, status changed to {{AssetStatus:custody}}"``).
    """

    version: int
    changed_at: datetime
    change_type: str
    modified_by: str
    summary: str


@dataclass(frozen=True)
class VersionDiff:
    """Structured field-level diff for a single history version.

    Attributes:
        version: The history version number.
        changed_at: When the change was recorded.
        change_type: One of ``INSERT``, ``UPDATE``, ``DELETE``.
        modified_by: The user who made the change.
        diffs: List of individual field-level changes.
    """

    version: int
    changed_at: datetime
    change_type: str
    modified_by: str
    diffs: list[FieldDiff] = field(default_factory=list)


# ── Pydantic response schemas ───────────────────────────────────


class VersionSummaryResponse(BaseModel):
    """API response model matching :class:`VersionSummary`."""

    version: int
    changed_at: datetime
    change_type: str
    modified_by: str
    summary: str


class FieldDiffResponse(BaseModel):
    """API response model for a single field-level diff."""

    field: str
    old_value: Any
    new_value: Any
    label: str
    field_type: str


class VersionDiffResponse(BaseModel):
    """API response model matching :class:`VersionDiff`."""

    version: int
    changed_at: datetime
    change_type: str
    modified_by: str
    diffs: list[FieldDiffResponse]
