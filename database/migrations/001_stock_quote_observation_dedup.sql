-- Preserve all existing quote snapshots. Only new observations receive
-- a source_observation_key; the unique index prevents future duplicates.
ALTER TABLE stock_quotes
    ADD COLUMN IF NOT EXISTS source_observation_key TEXT;

CREATE UNIQUE INDEX IF NOT EXISTS uq_stock_quote_source_observation
    ON stock_quotes (source, source_observation_key)
    WHERE source_observation_key IS NOT NULL;
