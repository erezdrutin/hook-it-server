"""Comprehensive tests for the ChangelogEngine.

Covers: model introspection, auto-detection of field types, core diffs, token
formatting, INSERT/UPDATE/DELETE, null transitions, array fields, excluded
fields, summary composition, run_diff(), all override points, ABC enforcement,
dict-based records, FieldMeta override in info, value comparison edge cases.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

import pytest
from sqlalchemy import DateTime, Float, Integer, String
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from common.core_entity.changelog.engine import ChangelogEngine
from common.core_entity.changelog.models import FieldDiff, FieldMeta, FieldType, VersionDiff

# ── SQLAlchemy test model ───────────────────────────────────────


class _Base(DeclarativeBase):
    pass


class WidgetStatus(str, Enum):
    Active = "active"
    Disposed = "disposed"
    Archived = "Archived"


class WidgetHistoryModel(_Base):
    """Minimal SQLAlchemy model that mirrors a real History table.

    Only columns with ``info={"changelog": ...}`` are tracked.
    """

    __tablename__ = "widget_history"

    # ── History / audit columns (NOT tracked) ──
    history_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    id: Mapped[str] = mapped_column(String(36))
    version: Mapped[int] = mapped_column(Integer)
    changed_at: Mapped[datetime] = mapped_column(DateTime)
    change_type: Mapped[str] = mapped_column(String(10))
    modified_by: Mapped[str] = mapped_column(String(64))
    organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    created_by: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    modified_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # ── Tracked business columns ──
    status: Mapped[str] = mapped_column(
        SAEnum(
            WidgetStatus,
            name="widgetstatus",
            create_constraint=False,
            native_enum=False,
            values_callable=lambda o: [e.value for e in o],
        ),
        info={"changelog": "status"},
    )
    name: Mapped[str | None] = mapped_column(String(256), nullable=True, info={"changelog": "name"})
    account_id: Mapped[str | None] = mapped_column(UUID(as_uuid=True), nullable=True, info={"changelog": "assigned to"})
    site_id: Mapped[str | None] = mapped_column(UUID(as_uuid=True), nullable=True, info={"changelog": "site"})
    cost: Mapped[float | None] = mapped_column(Float, nullable=True, info={"changelog": "cost"})
    tags: Mapped[list | None] = mapped_column(ARRAY(String(256)), nullable=True, info={"changelog": "tags"})
    warranties: Mapped[dict | None] = mapped_column(JSONB, nullable=True, info={"changelog": "warranties"})
    checkin_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, info={"changelog": "check-in date"})

    # ── NOT tracked (no info) ──
    image_url: Mapped[str | None] = mapped_column(String(256), nullable=True)


# ── Concrete engine + helpers ───────────────────────────────────


class WidgetChangelogEngine(ChangelogEngine):
    """Minimal concrete subclass — delegates entirely to default helpers."""

    def __init__(self, **kwargs) -> None:
        super().__init__(entity_name="Widget", entity_model=WidgetHistoryModel, **kwargs)

    def _build_field_summary(self, diff: FieldDiff) -> str:
        return self._default_field_summary(diff)


@dataclass
class Rec:
    """Lightweight record for passing to run(). Avoids needing a DB session."""

    history_id: int
    version: int
    changed_at: datetime
    change_type: str
    modified_by: str
    id: str
    organization_id: uuid.UUID = uuid.UUID("00000000-0000-0000-0000-000000000001")
    created_by: str = "system"
    created_at: datetime | None = None
    modified_at: datetime | None = None
    status: str | None = None
    name: str | None = None
    account_id: str | None = None
    site_id: str | None = None
    cost: float | None = None
    tags: list[str] | None = None
    warranties: dict | None = None
    checkin_date: datetime | None = None
    image_url: str | None = None


def _ts(minute: int = 0) -> datetime:
    return datetime(2025, 1, 15, 10, minute, 0)


def _rec(version: int, change_type: str = "UPDATE", **kw) -> Rec:
    return Rec(
        history_id=version,
        version=version,
        changed_at=_ts(version),
        change_type=change_type,
        modified_by="user@example.com",
        id="entity-1",
        **kw,
    )


@pytest.fixture
def engine() -> WidgetChangelogEngine:
    return WidgetChangelogEngine()


# ── Model introspection ────────────────────────────────────────


class TestModelIntrospection:
    def test_registry_built_from_model(self, engine: WidgetChangelogEngine):
        reg = engine._field_registry
        assert "status" in reg
        assert "account_id" in reg
        assert "tags" in reg
        assert "warranties" in reg
        assert "checkin_date" in reg

    def test_unannotated_columns_excluded(self, engine: WidgetChangelogEngine):
        reg = engine._field_registry
        assert "image_url" not in reg
        assert "history_id" not in reg
        assert "organization_id" not in reg

    def test_enum_auto_detected(self, engine: WidgetChangelogEngine):
        meta = engine._field_registry["status"]
        assert meta.field_type == FieldType.ENUM
        assert meta.enum_name == "WidgetStatus"
        assert meta.label == "status"

    def test_entity_ref_auto_detected(self, engine: WidgetChangelogEngine):
        meta = engine._field_registry["account_id"]
        assert meta.field_type == FieldType.ENTITY_REF
        assert meta.entity == "account"
        assert meta.label == "assigned to"

    def test_array_auto_detected(self, engine: WidgetChangelogEngine):
        assert engine._field_registry["tags"].field_type == FieldType.ARRAY

    def test_jsonb_auto_detected(self, engine: WidgetChangelogEngine):
        assert engine._field_registry["warranties"].field_type == FieldType.JSONB

    def test_datetime_auto_detected(self, engine: WidgetChangelogEngine):
        assert engine._field_registry["checkin_date"].field_type == FieldType.DATE

    def test_plain_auto_detected(self, engine: WidgetChangelogEngine):
        meta = engine._field_registry["name"]
        assert meta.field_type == FieldType.PLAIN
        assert meta.label == "name"

    def test_explicit_field_meta_override(self):
        """A FieldMeta instance in info bypasses auto-detection entirely."""

        class OverrideBase(DeclarativeBase):
            pass

        class CustomModel(OverrideBase):
            __tablename__ = "custom_history"
            history_id: Mapped[int] = mapped_column(Integer, primary_key=True)
            receiver_id: Mapped[str | None] = mapped_column(
                UUID(as_uuid=True),
                nullable=True,
                info={"changelog": FieldMeta(field_type=FieldType.ENTITY_REF, label="received by", entity="account")},
            )

        reg = ChangelogEngine._build_registry(CustomModel)
        assert reg["receiver_id"].entity == "account"
        assert reg["receiver_id"].label == "received by"


# ── ABC enforcement ─────────────────────────────────────────────


class TestABCEnforcement:
    def test_cannot_instantiate_base_class(self):
        with pytest.raises(TypeError, match="Can't instantiate abstract class"):
            ChangelogEngine(entity_name="X", entity_model=WidgetHistoryModel)  # type: ignore[abstract]

    def test_subclass_missing_abstract_method_raises(self):
        with pytest.raises(TypeError, match="Can't instantiate abstract class"):

            class Incomplete(ChangelogEngine):
                def __init__(self) -> None:
                    super().__init__(entity_name="X", entity_model=WidgetHistoryModel)

            Incomplete()  # type: ignore[abstract]


# ── Empty / single record ──────────────────────────────────────


class TestEmptyAndSingle:
    def test_empty_input(self, engine: WidgetChangelogEngine):
        assert engine.run([]) == []
        assert engine.run_diff([]) == []

    def test_single_insert(self, engine: WidgetChangelogEngine):
        result = engine.run([_rec(1, "INSERT", status="active")])
        assert result[0].summary == "Widget created"
        assert result[0].change_type == "INSERT"

    def test_single_insert_diff_empty(self, engine: WidgetChangelogEngine):
        assert engine.run_diff([_rec(1, "INSERT")])[0].diffs == []


# ── UPDATE diffs ───────────────────────────────────────────────


class TestUpdateDiffs:
    def test_single_field(self, engine: WidgetChangelogEngine):
        recs = [_rec(1, "INSERT", status="active"), _rec(2, status="disposed")]
        assert engine.run(recs)[1].summary == "Status changed from {{WidgetStatus:active}} to {{WidgetStatus:disposed}}"

    def test_multiple_fields(self, engine: WidgetChangelogEngine):
        recs = [_rec(1, "INSERT", status="active", name="A"), _rec(2, status="disposed", name="B")]
        lower = engine.run(recs)[1].summary.lower()
        assert "status" in lower and "name" in lower

    def test_no_tracked_changes(self, engine: WidgetChangelogEngine):
        recs = [_rec(1, "INSERT", status="active"), _rec(2, status="active")]
        assert engine.run(recs)[1].summary == "No tracked field changes"

    def test_consecutive_versions(self, engine: WidgetChangelogEngine):
        recs = [
            _rec(1, "INSERT", status="active", name="A"),
            _rec(2, status="disposed", name="A"),
            _rec(3, status="disposed", name="B"),
        ]
        summaries = engine.run(recs)
        assert "status" in summaries[1].summary.lower() and "name" not in summaries[1].summary.lower()
        assert "name" in summaries[2].summary.lower() and "status" not in summaries[2].summary.lower()


# ── Entity ref tokens ─────────────────────────────────────────


class TestEntityRefTokens:
    def test_ref_set(self, engine: WidgetChangelogEngine):
        uid = str(uuid.uuid4())
        assert f"{{{{account:{uid}}}}}" in engine.run([_rec(1, "INSERT"), _rec(2, account_id=uid)])[1].summary

    def test_ref_cleared(self, engine: WidgetChangelogEngine):
        uid = str(uuid.uuid4())
        s = engine.run([_rec(1, "INSERT", account_id=uid), _rec(2, account_id=None)])[1].summary
        assert "assigned to cleared" in s.lower() and f"{{{{account:{uid}}}}}" in s

    def test_ref_changed(self, engine: WidgetChangelogEngine):
        old, new = str(uuid.uuid4()), str(uuid.uuid4())
        s = engine.run([_rec(1, "INSERT", account_id=old), _rec(2, account_id=new)])[1].summary
        assert f"{{{{account:{old}}}}}" in s and f"{{{{account:{new}}}}}" in s

    def test_two_refs(self, engine: WidgetChangelogEngine):
        a, b = str(uuid.uuid4()), str(uuid.uuid4())
        s = engine.run([_rec(1, "INSERT"), _rec(2, account_id=a, site_id=b)])[1].summary
        assert f"{{{{account:{a}}}}}" in s and f"{{{{site:{b}}}}}" in s


# ── Enum tokens ────────────────────────────────────────────────


class TestEnumTokens:
    def test_enum_tokens(self, engine: WidgetChangelogEngine):
        s = engine.run([_rec(1, "INSERT", status="active"), _rec(2, status="disposed")])[1].summary
        assert "{{WidgetStatus:active}}" in s and "{{WidgetStatus:disposed}}" in s


# ── Null transitions ──────────────────────────────────────────


class TestNullTransitions:
    def test_null_to_value(self, engine: WidgetChangelogEngine):
        assert "cost set to 99.5" in engine.run([_rec(1, "INSERT"), _rec(2, cost=99.5)])[1].summary.lower()

    def test_value_to_null(self, engine: WidgetChangelogEngine):
        assert "cost cleared" in engine.run([_rec(1, "INSERT", cost=99.5), _rec(2, cost=None)])[1].summary.lower()


# ── Array fields ──────────────────────────────────────────────


class TestArrayFields:
    def test_changed(self, engine: WidgetChangelogEngine):
        assert (
            "laptop, refurb"
            in engine.run([_rec(1, "INSERT", tags=["laptop"]), _rec(2, tags=["laptop", "refurb"])])[1].summary.lower()
        )

    def test_set_from_null(self, engine: WidgetChangelogEngine):
        assert "tags set to new" in engine.run([_rec(1, "INSERT"), _rec(2, tags=["new"])])[1].summary.lower()

    def test_cleared(self, engine: WidgetChangelogEngine):
        assert "tags cleared" in engine.run([_rec(1, "INSERT", tags=["old"]), _rec(2, tags=None)])[1].summary.lower()


# ── DELETE ────────────────────────────────────────────────────


class TestDelete:
    def test_summary(self, engine: WidgetChangelogEngine):
        r = engine.run([_rec(1, "INSERT"), _rec(2, "DELETE")])[1]
        assert r.summary == "Widget deleted" and r.change_type == "DELETE"

    def test_diff_empty(self, engine: WidgetChangelogEngine):
        assert engine.run_diff([_rec(1, "INSERT"), _rec(2, "DELETE")])[1].diffs == []


# ── Excluded fields ───────────────────────────────────────────


class TestExcludedFields:
    def test_defaults(self, engine: WidgetChangelogEngine):
        """modified_by is not in field_registry so no diff is produced regardless.
        Verify audit/organization fields never leak into diffs."""
        r1 = Rec(history_id=1, version=1, changed_at=_ts(1), change_type="INSERT", modified_by="alice", id="e1")
        r2 = Rec(history_id=2, version=2, changed_at=_ts(2), change_type="UPDATE", modified_by="bob", id="e1")
        diffs = engine.run_diff([r1, r2])[1].diffs
        assert all(d.field not in {"modified_by", "organization_id"} for d in diffs)

    def test_custom(self):
        eng = WidgetChangelogEngine(excluded_fields=frozenset({"cost"}))
        s = eng.run([_rec(1, "INSERT", cost=10.0, name="A"), _rec(2, cost=20.0, name="B")])[1].summary.lower()
        assert "cost" not in s and "name" in s


# ── Summary composition ──────────────────────────────────────


class TestSummaryComposition:
    def test_capitalised(self, engine: WidgetChangelogEngine):
        assert engine.run([_rec(1, "INSERT", status="active"), _rec(2, status="disposed")])[1].summary[0].isupper()

    def test_semicolon(self, engine: WidgetChangelogEngine):
        assert (
            "; "
            in engine.run([_rec(1, "INSERT", status="active", name="A"), _rec(2, status="disposed", name="B")])[
                1
            ].summary
        )


# ── run_diff() ───────────────────────────────────────────────


class TestRunDiff:
    def test_structure(self, engine: WidgetChangelogEngine):
        result = engine.run_diff([_rec(1, "INSERT", status="active"), _rec(2, status="disposed")])
        assert all(isinstance(r, VersionDiff) for r in result)

    def test_details(self, engine: WidgetChangelogEngine):
        diffs = engine.run_diff([_rec(1, "INSERT", status="active", name="A"), _rec(2, status="disposed", name="B")])
        fields = {d.field for d in diffs[1].diffs}
        assert fields == {"status", "name"}
        sd = next(d for d in diffs[1].diffs if d.field == "status")
        assert sd.old_value == "active" and sd.new_value == "disposed" and sd.meta.field_type == FieldType.ENUM


# ── Subclass overrides ───────────────────────────────────────


class TestSubclassOverrides:
    def test_build_field_summary(self):
        class Custom(WidgetChangelogEngine):
            def _build_field_summary(self, diff: FieldDiff) -> str:
                if diff.field == "account_id" and diff.new_value and not diff.old_value:
                    return f"checked out to {self._format_value(diff.new_value, diff.meta)}"
                return self._default_field_summary(diff)

        uid = str(uuid.uuid4())
        s = Custom().run([_rec(1, "INSERT"), _rec(2, account_id=uid)])[1].summary
        assert f"{{{{account:{uid}}}}}" in s and "checked out to" in s.lower()

    def test_compose_summary(self):
        class Pipe(WidgetChangelogEngine):
            def _compose_summary(self, parts, diffs, current):
                return " | ".join(p.capitalize() for p in parts)

        assert (
            " | "
            in Pipe()
            .run([_rec(1, "INSERT", status="active", name="A"), _rec(2, status="disposed", name="B")])[1]
            .summary
        )

    def test_insert_summary(self):
        class Verbose(WidgetChangelogEngine):
            def _build_insert_summary(self, record):
                return f"Created '{self._get_attr(record, 'name') or 'unknown'}'"

        assert Verbose().run([_rec(1, "INSERT", name="X1")])[0].summary == "Created 'X1'"

    def test_delete_summary(self):
        class Custom(WidgetChangelogEngine):
            def _build_delete_summary(self, record):
                return "Permanently removed"

        assert Custom().run([_rec(1, "INSERT"), _rec(2, "DELETE")])[1].summary == "Permanently removed"

    def test_filter_diffs(self):
        class NoName(WidgetChangelogEngine):
            def _filter_diffs(self, diffs):
                return [d for d in super()._filter_diffs(diffs) if d.field != "name"]

        s = NoName().run([_rec(1, "INSERT", status="active", name="A"), _rec(2, status="disposed", name="B")])
        assert "name" not in s[1].summary.lower() and "status" in s[1].summary.lower()


# ── Dict-based records ────────────────────────────────────────


class TestDictRecords:
    def test_run(self, engine: WidgetChangelogEngine):
        recs = [
            {
                "history_id": 1,
                "version": 1,
                "changed_at": _ts(1),
                "change_type": "INSERT",
                "modified_by": "a",
                "id": "e1",
                "status": "active",
            },
            {
                "history_id": 2,
                "version": 2,
                "changed_at": _ts(2),
                "change_type": "UPDATE",
                "modified_by": "b",
                "id": "e1",
                "status": "disposed",
            },
        ]
        result = engine.run(recs)
        assert result[0].summary == "Widget created"
        assert "{{WidgetStatus:disposed}}" in result[1].summary


# ── _values_equal edge cases ─────────────────────────────────


class TestValuesEqual:
    def test_both_none(self):
        assert ChangelogEngine._values_equal(None, None) is True

    def test_one_none(self):
        assert ChangelogEngine._values_equal(None, "x") is False

    def test_uuid_vs_string(self):
        uid = uuid.uuid4()
        assert ChangelogEngine._values_equal(uid, str(uid)) is True

    def test_enum_vs_string(self):
        assert ChangelogEngine._values_equal(WidgetStatus.Active, "active") is True

    def test_numeric(self):
        assert ChangelogEngine._values_equal(1.0, 1) is True


# ── Entity name ──────────────────────────────────────────────


class TestEntityName:
    def test_insert(self, engine: WidgetChangelogEngine):
        assert engine.run([_rec(1, "INSERT")])[0].summary == "Widget created"

    def test_delete(self, engine: WidgetChangelogEngine):
        assert engine.run([_rec(1, "INSERT"), _rec(2, "DELETE")])[1].summary == "Widget deleted"

    def test_custom_name(self):
        class AssetEngine(ChangelogEngine):
            def __init__(self) -> None:
                super().__init__(entity_name="Asset", entity_model=WidgetHistoryModel)

            def _build_field_summary(self, diff: FieldDiff) -> str:
                return self._default_field_summary(diff)

        r = AssetEngine().run([_rec(1, "INSERT"), _rec(2, "DELETE")])
        assert r[0].summary == "Asset created" and r[1].summary == "Asset deleted"

    def test_update_without_prior(self, engine: WidgetChangelogEngine):
        assert engine.run([_rec(5, "UPDATE", status="active")])[0].summary == "Widget created"
