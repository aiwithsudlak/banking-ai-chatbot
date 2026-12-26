
-- ==========================================
-- Lala Bank RAG: SQLite database schema
-- Schema version: 1
-- ==========================================

CREATE TABLE documents (
    document_id TEXT PRIMARY KEY,
    source_path TEXT NOT NULL UNIQUE,

    content_hash TEXT,
    document_version INTEGER NOT NULL DEFAULT 0,

    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'deleted')),

    indexed_at TEXT,

    created_at TEXT NOT NULL
        DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),

    updated_at TEXT NOT NULL
        DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),

    CHECK (document_version >= 0)
);


CREATE TABLE chunks (
    chunk_id TEXT PRIMARY KEY,

    document_id TEXT NOT NULL,

    content_hash TEXT NOT NULL,
    heading_path TEXT NOT NULL DEFAULT '[]',

    chunk_index INTEGER NOT NULL,
    token_count INTEGER NOT NULL,

    qdrant_point_id TEXT NOT NULL UNIQUE,

    created_at TEXT NOT NULL
        DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),

    FOREIGN KEY (document_id)
        REFERENCES documents(document_id)
        ON DELETE CASCADE,

    CHECK (chunk_index >= 0),
    CHECK (token_count >= 0)
);


CREATE TABLE ingestion_runs (
    run_id TEXT PRIMARY KEY,

    status TEXT NOT NULL DEFAULT 'running'
        CHECK (status IN ('running', 'succeeded', 'failed')),

    started_at TEXT NOT NULL
        DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),

    completed_at TEXT,

    added_count INTEGER NOT NULL DEFAULT 0,
    modified_count INTEGER NOT NULL DEFAULT 0,
    deleted_count INTEGER NOT NULL DEFAULT 0,
    unchanged_count INTEGER NOT NULL DEFAULT 0,
    failed_count INTEGER NOT NULL DEFAULT 0,

    error_message TEXT,

    CHECK (added_count >= 0),
    CHECK (modified_count >= 0),
    CHECK (deleted_count >= 0),
    CHECK (unchanged_count >= 0),
    CHECK (failed_count >= 0)
);


-- Query performance indexes

CREATE INDEX idx_documents_status
    ON documents(status);

CREATE INDEX idx_chunks_document_id
    ON chunks(document_id);

CREATE INDEX idx_ingestion_runs_started_at
    ON ingestion_runs(started_at);
