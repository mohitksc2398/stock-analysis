
-- RAG-specific database schema
-- Existing NSE MCP tables remain untouched.

CREATE EXTENSION IF NOT EXISTS vector;

-- Store document-level information
CREATE TABLE IF NOT EXISTS rag_documents (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    document_title TEXT NOT NULL,
    source_file TEXT NOT NULL,
    file_type VARCHAR(10) NOT NULL
        CHECK (file_type IN ('pdf', 'txt', 'md')),

    company_name TEXT,
    nse_symbol VARCHAR(30),
    document_type VARCHAR(100),

    status VARCHAR(20) NOT NULL DEFAULT 'processing'
        CHECK (status IN ('processing', 'completed', 'failed')),

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Store document chunks and their embeddings
CREATE TABLE IF NOT EXISTS rag_chunks (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    document_id BIGINT NOT NULL
        REFERENCES rag_documents(id) ON DELETE CASCADE,

    chunk_index INTEGER NOT NULL,
    page_number INTEGER,
    chunk_text TEXT NOT NULL,

    embedding VECTOR(768) NOT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_rag_document_chunk
        UNIQUE (document_id, chunk_index)
);

-- Document lookup indexes
CREATE INDEX IF NOT EXISTS idx_rag_chunks_document_id
    ON rag_chunks(document_id);

CREATE INDEX IF NOT EXISTS idx_rag_documents_symbol
    ON rag_documents(nse_symbol);

CREATE INDEX IF NOT EXISTS idx_rag_documents_type
    ON rag_documents(document_type);

-- Semantic similarity index
CREATE INDEX IF NOT EXISTS idx_rag_chunks_embedding
    ON rag_chunks
    USING hnsw (embedding vector_cosine_ops);
