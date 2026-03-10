"""Helpers for generating temporal history DDL and Alembic migration artifacts.

Each table that requires full history tracking should use these helpers to create:
- A sibling ``<table_name>_history`` table that captures row snapshots.
- A trigger function that writes to the history table on INSERT/UPDATE/DELETE.
- An AFTER trigger bound to the original table.

Usage in an Alembic migration::

    from common.async_sqlalchemy_client.temporal import create_temporal_artifacts, drop_temporal_artifacts

    def upgrade():
        # ... create main table ...
        create_temporal_artifacts(op, "asset", [("id", "UUID"), ("name", "VARCHAR(256)")])

    def downgrade():
        drop_temporal_artifacts(op, "asset")
        # ... drop main table ...
"""

from __future__ import annotations


def get_history_table_ddl(table_name: str, columns_sql: str) -> str:
    """Return CREATE TABLE SQL for a ``<table_name>_history`` snapshot table.

    The history table contains all columns from the original table plus four
    extra columns that record the history metadata:

    - ``history_id`` – serial primary key unique to the history table.
    - ``version`` – monotonically incrementing integer per original row ``id``.
    - ``changed_at`` – timestamp defaulting to ``NOW()`` when the row was written.
    - ``change_type`` – one of ``INSERT``, ``UPDATE``, or ``DELETE``.

    Args:
        table_name: The name of the original table (without ``_history`` suffix).
        columns_sql: A comma-separated SQL fragment describing the original table
            columns, e.g. ``"id UUID, name VARCHAR(256), organization_id UUID"``.

    Returns:
        A ``CREATE TABLE IF NOT EXISTS`` SQL string for the history table.
    """
    return f"""
CREATE TABLE IF NOT EXISTS {table_name}_history (
    history_id SERIAL PRIMARY KEY,
    {columns_sql},
    version INTEGER NOT NULL DEFAULT 1,
    changed_at TIMESTAMP NOT NULL DEFAULT NOW(),
    change_type VARCHAR(10) NOT NULL
);
""".strip()


def get_trigger_function_ddl(table_name: str, column_names: list[str]) -> str:
    """Return CREATE OR REPLACE FUNCTION SQL for the history trigger function.

    The trigger function copies the affected row into ``<table_name>_history``
    and sets ``version`` by looking up the maximum existing version for that
    ``id`` in the history table and incrementing by one.

    - On ``INSERT``: copies ``NEW``.
    - On ``UPDATE``: copies ``NEW`` (the state after the change).
    - On ``DELETE``: copies ``OLD`` with ``change_type = 'DELETE'``.

    Args:
        table_name: The name of the original table.
        column_names: The ordered list of column names from the original table.

    Returns:
        A ``CREATE OR REPLACE FUNCTION`` SQL string for the trigger function.
    """
    # Build explicit column lists for the INSERT INTO ... VALUES (...) statements.
    # This avoids the ROW.* expansion issue with the history_id SERIAL column.
    target_cols = ", ".join(column_names) + ", version, changed_at, change_type"
    old_vals = ", ".join(f"OLD.{c}" for c in column_names)
    new_vals = ", ".join(f"NEW.{c}" for c in column_names)

    return f"""
CREATE OR REPLACE FUNCTION {table_name}_history_trigger_fn()
RETURNS TRIGGER AS $$
DECLARE
    next_version INTEGER;
BEGIN
    IF (TG_OP = 'DELETE') THEN
        SELECT COALESCE(MAX(version), 0) + 1
          INTO next_version
          FROM {table_name}_history
         WHERE id = OLD.id;

        INSERT INTO {table_name}_history ({target_cols})
        VALUES ({old_vals}, next_version, NOW(), 'DELETE');
        RETURN OLD;
    ELSIF (TG_OP = 'UPDATE') THEN
        SELECT COALESCE(MAX(version), 0) + 1
          INTO next_version
          FROM {table_name}_history
         WHERE id = NEW.id;

        INSERT INTO {table_name}_history ({target_cols})
        VALUES ({new_vals}, next_version, NOW(), 'UPDATE');
        RETURN NEW;
    ELSIF (TG_OP = 'INSERT') THEN
        SELECT COALESCE(MAX(version), 0) + 1
          INTO next_version
          FROM {table_name}_history
         WHERE id = NEW.id;

        INSERT INTO {table_name}_history ({target_cols})
        VALUES ({new_vals}, next_version, NOW(), 'INSERT');
        RETURN NEW;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;
""".strip()


def get_trigger_ddl(table_name: str) -> str:
    """Return CREATE TRIGGER SQL that fires after every DML operation on the table.

    The trigger fires AFTER INSERT OR UPDATE OR DELETE on the original table
    and executes the corresponding trigger function for each affected row.

    Args:
        table_name: The name of the original table.

    Returns:
        A ``CREATE TRIGGER`` SQL string.
    """
    return f"""
CREATE TRIGGER {table_name}_history_trigger
AFTER INSERT OR UPDATE OR DELETE ON {table_name}
FOR EACH ROW EXECUTE FUNCTION {table_name}_history_trigger_fn();
""".strip()


def create_temporal_artifacts(op: object, table_name: str, columns: list[tuple[str, str]]) -> None:
    """Alembic upgrade helper: create the history table, trigger function, and trigger.

    Generates DDL for the three temporal artifacts and executes them via the
    Alembic ``op`` object so they are recorded in the migration revision.

    Args:
        op: The Alembic ``Operations`` object (``op`` in an Alembic migration file).
        table_name: The name of the original table.
        columns: A list of ``(column_name, column_type)`` tuples reflecting the
            columns of the original table, e.g.
            ``[("id", "UUID"), ("name", "VARCHAR(256)"), ("organization_id", "UUID")]``.
    """
    columns_sql = ",\n    ".join(f"{col_name} {col_type}" for col_name, col_type in columns)
    column_names = [col_name for col_name, _ in columns]

    op.execute(get_history_table_ddl(table_name, columns_sql))
    op.execute(get_trigger_function_ddl(table_name, column_names))
    op.execute(get_trigger_ddl(table_name))


def drop_temporal_artifacts(op: object, table_name: str) -> None:
    """Alembic downgrade helper: drop the trigger, trigger function, and history table.

    Executes DROP statements in reverse dependency order so that the downgrade
    migration is the clean inverse of ``create_temporal_artifacts``.

    Args:
        op: The Alembic ``Operations`` object (``op`` in an Alembic migration file).
        table_name: The name of the original table whose artifacts should be dropped.
    """
    op.execute(f"DROP TRIGGER IF EXISTS {table_name}_history_trigger ON {table_name};")
    op.execute(f"DROP FUNCTION IF EXISTS {table_name}_history_trigger_fn();")
    op.execute(f"DROP TABLE IF EXISTS {table_name}_history;")
