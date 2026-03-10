from __future__ import annotations

# ──────────────────────────────────────────────────────────────────
# Fields that the engine always excludes from diff computation.
# These come from HistoryMixin, OrganizationMixin, AuditMixin and
# internal identifiers — they are metadata about the change itself,
# not part of the entity's business state.
# ──────────────────────────────────────────────────────────────────

DEFAULT_EXCLUDED_FIELDS: frozenset[str] = frozenset(
    {
        # HistoryMixin
        "history_id",
        "version",
        "changed_at",
        "change_type",
        # OrganizationMixin
        "organization_id",
        # AuditMixin / CreateAuditMixin
        "created_by",
        "created_at",
        "modified_by",
        "modified_at",
        # Primary key
        "id",
    }
)

# ──────────────────────────────────────────────────────────────────
# Token formatting
# ──────────────────────────────────────────────────────────────────

CHANGELOG_INFO_KEY = "changelog"
"""Key used in SQLAlchemy ``mapped_column(info={...})`` to mark a column as
tracked by the changelog engine."""

TOKEN_OPEN = "{{"
TOKEN_CLOSE = "}}"


def format_token(token_type: str, value: str) -> str:
    """Build an injectable token string.

    Examples::

        >>> format_token("account", "abc-123")
        '{{account:abc-123}}'
        >>> format_token("AssetStatus", "custody")
        '{{AssetStatus:custody}}'
    """
    return f"{TOKEN_OPEN}{token_type}:{value}{TOKEN_CLOSE}"
