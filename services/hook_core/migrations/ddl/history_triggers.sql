-- Generic history-tracking trigger function.
-- Works for any entity table whose history table follows the convention:
--   <entity>_history with columns:
--     history_id (serial PK), version, changed_at, change_type,
--     then ALL columns from the source entity table (same names, same order).
--
-- Attach via:
--   CREATE TRIGGER trg_<entity>_history
--   AFTER INSERT OR UPDATE OR DELETE ON <entity>
--   FOR EACH ROW EXECUTE FUNCTION track_history();

CREATE OR REPLACE FUNCTION track_history()
RETURNS TRIGGER AS $$
DECLARE
    _version INT;
    _row RECORD;
    _history_table TEXT := TG_TABLE_NAME || '_history';
    _entity_cols TEXT;
BEGIN
    IF TG_OP = 'DELETE' THEN
        _row := OLD;
    ELSE
        _row := NEW;
    END IF;

    -- Next version for this entity id.
    EXECUTE format(
        'SELECT COALESCE(MAX(version), 0) + 1 FROM %I WHERE id = $1',
        _history_table
    ) INTO _version USING _row.id;

    -- Get entity table column names to use as explicit target columns.
    SELECT string_agg(quote_ident(column_name), ', ' ORDER BY ordinal_position)
    INTO _entity_cols
    FROM information_schema.columns
    WHERE table_name = TG_TABLE_NAME
      AND table_schema = TG_TABLE_SCHEMA;

    -- Insert into history: let history_id auto-increment,
    -- set version/changed_at/change_type, then all entity columns.
    EXECUTE format(
        'INSERT INTO %I (version, changed_at, change_type, %s)
         SELECT $1, now(), $2, src.*
         FROM (SELECT (jsonb_populate_record(NULL::%I, $3)).*) AS src',
        _history_table,
        _entity_cols,
        TG_TABLE_NAME
    ) USING _version, TG_OP, to_jsonb(_row);

    RETURN CASE WHEN TG_OP = 'DELETE' THEN OLD ELSE NEW END;
END;
$$ LANGUAGE plpgsql;
