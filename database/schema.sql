
-- =====================================================
-- STOCK ANALYSIS
-- Initial PostgreSQL Database Schema
-- =====================================================

-- -----------------------------------------------------
-- 1. STOCK INSTRUMENTS
-- Stores NSE-listed stock identities.
-- -----------------------------------------------------

CREATE TABLE IF NOT EXISTS instruments (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    exchange VARCHAR(20) NOT NULL DEFAULT 'NSE',
    symbol VARCHAR(50) NOT NULL,
    company_name VARCHAR(255),
    series VARCHAR(20),

    instrument_type VARCHAR(30) DEFAULT 'EQUITY',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_instrument
        UNIQUE (exchange, symbol, series)
);


-- -----------------------------------------------------
-- 2. STOCK QUOTES
-- Stores historical stock quote snapshots.
-- Never overwrite previous snapshots.
-- -----------------------------------------------------

CREATE TABLE IF NOT EXISTS stock_quotes (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    instrument_id BIGINT NOT NULL
        REFERENCES instruments(id),

    open_price NUMERIC(20, 4),
    high_price NUMERIC(20, 4),
    low_price NUMERIC(20, 4),
    previous_close NUMERIC(20, 4),
    last_traded_price NUMERIC(20, 4),

    change_value NUMERIC(20, 4),
    change_percent NUMERIC(12, 4),

    volume BIGINT,
    traded_value NUMERIC(24, 4),

    fifty_two_week_high NUMERIC(20, 4),
    fifty_two_week_low NUMERIC(20, 4),

    change_30d_percent NUMERIC(12, 4),

    market_timestamp TIMESTAMPTZ,
    retrieved_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    source VARCHAR(50) NOT NULL DEFAULT 'NSE_MCP',
    raw_payload JSONB,

    CONSTRAINT uq_stock_quote_snapshot
        UNIQUE (instrument_id, retrieved_at)
);


-- -----------------------------------------------------
-- 3. INDICES
-- Stores index identities and metadata.
-- -----------------------------------------------------

CREATE TABLE IF NOT EXISTS indices (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    exchange VARCHAR(20) NOT NULL DEFAULT 'NSE',
    index_name VARCHAR(100) NOT NULL,

    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_index
        UNIQUE (exchange, index_name)
);


-- -----------------------------------------------------
-- 4. INDEX QUOTES
-- Stores historical index snapshots.
-- -----------------------------------------------------

CREATE TABLE IF NOT EXISTS index_quotes (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    index_id BIGINT NOT NULL
        REFERENCES indices(id),

    open_value NUMERIC(20, 4),
    high_value NUMERIC(20, 4),
    low_value NUMERIC(20, 4),
    previous_close NUMERIC(20, 4),
    last_value NUMERIC(20, 4),

    change_value NUMERIC(20, 4),
    change_percent NUMERIC(12, 4),

    market_timestamp TIMESTAMPTZ,
    retrieved_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    source VARCHAR(50) NOT NULL DEFAULT 'NSE_MCP',
    raw_payload JSONB,

    CONSTRAINT uq_index_quote_snapshot
        UNIQUE (index_id, retrieved_at)
);


-- -----------------------------------------------------
-- 5. CORPORATE ACTIONS
-- Stores dividends, bonuses, splits and demergers.
-- -----------------------------------------------------

CREATE TABLE IF NOT EXISTS corporate_actions (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    instrument_id BIGINT NOT NULL
        REFERENCES instruments(id),

    ex_date DATE NOT NULL,
    action_type VARCHAR(50) NOT NULL,
    purpose TEXT,

    adjustment_factor NUMERIC(20, 8),

    source VARCHAR(50) NOT NULL DEFAULT 'NSE_MCP',
    raw_payload JSONB,

    retrieved_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_corporate_action
        UNIQUE (
            instrument_id,
            ex_date,
            action_type,
            purpose
        )
);


-- -----------------------------------------------------
-- 6. DATA INGESTION RUNS
-- Tracks NSE data retrieval and ingestion.
-- -----------------------------------------------------

CREATE TABLE IF NOT EXISTS data_ingestion_runs (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    source VARCHAR(50) NOT NULL,
    tool_name VARCHAR(150) NOT NULL,

    status VARCHAR(30) NOT NULL DEFAULT 'RUNNING',

    records_received INTEGER DEFAULT 0,
    records_inserted INTEGER DEFAULT 0,

    error_message TEXT,

    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ,

    CONSTRAINT chk_ingestion_status
        CHECK (
            status IN (
                'RUNNING',
                'SUCCESS',
                'PARTIAL',
                'FAILED'
            )
        )
);


-- =====================================================
-- INDEXES FOR COMMON RESEARCH QUERIES
-- =====================================================

CREATE INDEX IF NOT EXISTS idx_stock_quotes_instrument_time
    ON stock_quotes (instrument_id, retrieved_at DESC);

CREATE INDEX IF NOT EXISTS idx_stock_quotes_market_time
    ON stock_quotes (market_timestamp DESC);

CREATE INDEX IF NOT EXISTS idx_index_quotes_index_time
    ON index_quotes (index_id, retrieved_at DESC);

CREATE INDEX IF NOT EXISTS idx_corporate_actions_instrument_date
    ON corporate_actions (instrument_id, ex_date DESC);

CREATE INDEX IF NOT EXISTS idx_ingestion_runs_started
    ON data_ingestion_runs (started_at DESC);


-- =====================================================
-- END OF INITIAL SCHEMA
-- =====================================================
