from __future__ import annotations

from abc import ABC, abstractmethod
from enum import Enum
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime as SADateTime
from sqlalchemy import Enum as SAEnum
from sqlalchemy import inspect as sa_inspect
from sqlalchemy.dialects.postgresql import ARRAY as PG_ARRAY
from sqlalchemy.dialects.postgresql import JSONB as PG_JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from common.core_entity.changelog.consts import CHANGELOG_INFO_KEY, DEFAULT_EXCLUDED_FIELDS, format_token
from common.core_entity.changelog.models import FieldDiff, FieldMeta, FieldType, VersionDiff, VersionSummary

if TYPE_CHECKING:
    from sqlalchemy.orm import ColumnProperty


class ChangelogEngine(ABC):
    """Abstract base for entity changelog engines.

    Subclasses pass ``entity_name`` and ``entity_model`` (the History ORM class)
    to ``__init__``. The engine introspects the model's columns at init time and
    auto-builds its field registry from columns annotated with
    ``info={"changelog": "<label>"}`` in their ``mapped_column`` definition.

    Auto-detection rules (from SQLAlchemy column type):

    =========== ============== ========================
    Column type ``_id`` suffix Detected ``FieldType``
    =========== ============== ========================
    ``SAEnum``  —              ``ENUM``
    ``UUID``    yes            ``ENTITY_REF``
    ``ARRAY``   —              ``ARRAY``
    ``JSONB``   —              ``JSONB``
    ``DateTime``—              ``DATE``
    other       —              ``PLAIN``
    =========== ============== ========================

    For full control, pass a ``FieldMeta`` instance instead of a label string::

        mapped_column(..., info={"changelog": FieldMeta(...)})

    Subclass contract::

        class AssetChangelogEngine(ChangelogEngine):
            def __init__(self) -> None:
                super().__init__(entity_name="Asset", entity_model=AssetHistory)

            def _build_field_summary(self, diff: FieldDiff) -> str:
                if diff.field == "account_id" and diff.new_value and not diff.old_value:
                    return f"checked out to {self._format_value(diff.new_value, diff.meta)}"
                return self._default_field_summary(diff)
    """

    def __init__(self, entity_name: str, entity_model: type, *, excluded_fields: frozenset[str] = frozenset()) -> None:
        self._entity_name = entity_name
        self._entity_model = entity_model
        self._field_registry = self._build_registry(entity_model)
        self._excluded_fields = DEFAULT_EXCLUDED_FIELDS | excluded_fields

    # ── Public API ──────────────────────────────────────────────────

    def run(self, history_records: list[Any]) -> list[VersionSummary]:
        """Compute human-readable summaries for history snapshots.

        Args:
            history_records: History ORM rows for a single entity, ordered by
                ``version ASC``. The caller is responsible for ordering.
        """
        if not history_records:
            return []

        results: list[VersionSummary] = []
        prev = None

        for record in history_records:
            change_type = self._get_attr(record, "change_type")

            if change_type == "INSERT":
                summary = self._build_insert_summary(record)
            elif change_type == "DELETE":
                summary = self._build_delete_summary(record)
            elif prev is not None:
                diffs = self._compute_and_filter(prev, record)
                summary = self._summarise_diffs(diffs, record) if diffs else "No tracked field changes"
            else:
                summary = f"{self._entity_name} created"

            results.append(self._make_summary(record, summary))
            prev = record

        return results

    def run_diff(self, history_records: list[Any]) -> list[VersionDiff]:
        """Compute structured field-level diffs for history snapshots.

        Args:
            history_records: History ORM rows for a single entity, ordered by
                ``version ASC``.
        """
        if not history_records:
            return []

        results: list[VersionDiff] = []
        prev = None

        for record in history_records:
            change_type = self._get_attr(record, "change_type")
            diffs = self._compute_and_filter(prev, record) if prev and change_type == "UPDATE" else []

            results.append(
                VersionDiff(
                    version=self._get_attr(record, "version"),
                    changed_at=self._get_attr(record, "changed_at"),
                    change_type=change_type,
                    modified_by=self._get_attr(record, "modified_by"),
                    diffs=diffs,
                )
            )
            prev = record

        return results

    # ── Abstract (must override) ────────────────────────────────────

    @abstractmethod
    def _build_field_summary(self, diff: FieldDiff) -> str:
        """Build a human-readable text fragment for a single field change.

        Use ``self._default_field_summary(diff)`` for fields that need no
        custom narrative.
        """

    # ── Pipeline steps (may override) ───────────────────────────────

    def _filter_diffs(self, diffs: list[FieldDiff]) -> list[FieldDiff]:
        """Remove diffs for fields that should not appear in the changelog."""
        return [d for d in diffs if d.field not in self._excluded_fields]

    def _compose_summary(self, parts: list[str], diffs: list[FieldDiff], current: Any) -> str:
        """Combine multiple field-change fragments into a single summary string."""
        joined = "; ".join(parts)
        return joined[0].upper() + joined[1:] if joined else ""

    def _build_insert_summary(self, record: Any) -> str:
        """Build the summary for an INSERT (first version)."""
        return f"{self._entity_name} created"

    def _build_delete_summary(self, record: Any) -> str:
        """Build the summary for a DELETE change type."""
        return f"{self._entity_name} deleted"

    # ── Concrete helpers (call from _build_field_summary) ───────────

    def _default_field_summary(self, diff: FieldDiff) -> str:
        """Generic field-change text. Call from ``_build_field_summary``
        for fields that need no custom narrative."""
        label = diff.meta.label
        old_display = self._format_value(diff.old_value, diff.meta)
        new_display = self._format_value(diff.new_value, diff.meta)

        if diff.old_value is None:
            return f"{label} set to {new_display}"
        if diff.new_value is None:
            return f"{label} cleared (was {old_display})"
        return f"{label} changed from {old_display} to {new_display}"

    def _format_value(self, value: Any, meta: FieldMeta) -> str:
        """Format a field value for inclusion in a summary string.

        Produces injectable tokens for entity references and enums, and plain
        text for everything else.
        """
        if value is None:
            return "none"

        if meta.field_type == FieldType.ENTITY_REF:
            return format_token(meta.entity, str(value))

        if meta.field_type == FieldType.ENUM:
            enum_val = value.value if isinstance(value, Enum) else str(value)
            return format_token(meta.enum_name, str(enum_val))

        if meta.field_type == FieldType.ARRAY:
            if isinstance(value, list):
                return ", ".join(str(v) for v in value) if value else "empty"
            return str(value)

        return str(value)

    # ── Model introspection ─────────────────────────────────────────

    @staticmethod
    def _build_registry(model: type) -> dict[str, FieldMeta]:
        """Build a field registry by introspecting the SQLAlchemy model's columns.

        Only columns annotated with ``info={"changelog": "<label>"}`` (or a
        ``FieldMeta`` instance) are included.
        """
        registry: dict[str, FieldMeta] = {}
        col_prop: ColumnProperty
        for col_prop in sa_inspect(model).columns:
            changelog_value = col_prop.info.get(CHANGELOG_INFO_KEY)
            if changelog_value is None:
                continue

            if isinstance(changelog_value, FieldMeta):
                registry[col_prop.key] = changelog_value
                continue

            label = str(changelog_value)
            registry[col_prop.key] = ChangelogEngine._infer_field_meta(label, col_prop)

        return registry

    @staticmethod
    def _infer_field_meta(label: str, col: ColumnProperty) -> FieldMeta:
        """Derive a ``FieldMeta`` from a column's SQLAlchemy type."""
        col_type = col.type

        if isinstance(col_type, SAEnum) and col_type.enum_class is not None:
            return FieldMeta(field_type=FieldType.ENUM, label=label, enum_name=col_type.enum_class.__name__)

        if isinstance(col_type, PG_UUID) and col.key.endswith("_id"):
            return FieldMeta(field_type=FieldType.ENTITY_REF, label=label, entity=col.key.removesuffix("_id"))

        if isinstance(col_type, PG_ARRAY):
            return FieldMeta(field_type=FieldType.ARRAY, label=label)

        if isinstance(col_type, PG_JSONB):
            return FieldMeta(field_type=FieldType.JSONB, label=label)

        if isinstance(col_type, SADateTime):
            return FieldMeta(field_type=FieldType.DATE, label=label)

        return FieldMeta(field_type=FieldType.PLAIN, label=label)

    # ── Internal plumbing ───────────────────────────────────────────

    def _compute_diffs(self, prev: Any, curr: Any) -> list[FieldDiff]:
        """Compare two consecutive snapshots across all registered fields."""
        diffs: list[FieldDiff] = []
        for field_name, meta in self._field_registry.items():
            old_val = self._get_attr(prev, field_name)
            new_val = self._get_attr(curr, field_name)
            if not self._values_equal(old_val, new_val):
                diffs.append(FieldDiff(field=field_name, old_value=old_val, new_value=new_val, meta=meta))
        return diffs

    def _compute_and_filter(self, prev: Any, curr: Any) -> list[FieldDiff]:
        return self._filter_diffs(self._compute_diffs(prev, curr))

    def _summarise_diffs(self, diffs: list[FieldDiff], current: Any) -> str:
        parts = [self._build_field_summary(d) for d in diffs]
        return self._compose_summary(parts, diffs, current)

    def _make_summary(self, record: Any, summary: str) -> VersionSummary:
        return VersionSummary(
            version=self._get_attr(record, "version"),
            changed_at=self._get_attr(record, "changed_at"),
            change_type=self._get_attr(record, "change_type"),
            modified_by=self._get_attr(record, "modified_by"),
            summary=summary,
        )

    @staticmethod
    def _normalize(value: Any) -> str:
        """Normalize a value to a stable string for comparison."""
        if isinstance(value, Enum):
            return str(value.value)
        if isinstance(value, float) and value == int(value):
            return str(int(value))
        return str(value)

    @staticmethod
    def _values_equal(a: Any, b: Any) -> bool:
        """Compare two field values, normalising enums, UUIDs and numerics."""
        if a is None and b is None:
            return True
        if a is None or b is None:
            return False
        return ChangelogEngine._normalize(a) == ChangelogEngine._normalize(b)

    @staticmethod
    def _get_attr(obj: Any, name: str) -> Any:
        """Read an attribute from an ORM row or a dict-like object."""
        if isinstance(obj, dict):
            return obj.get(name)
        return getattr(obj, name, None)
