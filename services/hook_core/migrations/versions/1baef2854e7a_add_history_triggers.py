"""add_history_triggers

Revision ID: 1baef2854e7a
Revises: b3e19219d6e4
Create Date: 2026-03-08 15:56:11.687709

"""

from collections.abc import Sequence
from pathlib import Path

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "1baef2854e7a"
down_revision: str | None = "485ae73381fe"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Every entity table that has a corresponding <table>_history table.
_ENTITY_TABLES = [
    "account",
    "asset",
    "integration",
    "license",
    "location",
    "product",
    "shipment",
    "site",
    "storage",
    "supplier",
    "task",
    "template",
]


def upgrade() -> None:
    # Create the generic trigger function from the DDL file.
    ddl_path = Path(__file__).resolve().parent.parent / "ddl" / "history_triggers.sql"
    op.execute(ddl_path.read_text())

    # Attach trigger to every entity table.
    for table in _ENTITY_TABLES:
        op.execute(
            f"CREATE TRIGGER trg_{table}_history "
            f"AFTER INSERT OR UPDATE OR DELETE ON {table} "
            f"FOR EACH ROW EXECUTE FUNCTION track_history();"
        )


def downgrade() -> None:
    for table in _ENTITY_TABLES:
        op.execute(f"DROP TRIGGER IF EXISTS trg_{table}_history ON {table};")
    op.execute("DROP FUNCTION IF EXISTS track_history();")
