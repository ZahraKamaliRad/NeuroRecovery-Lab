-- NeuroRecovery Lab - pgvector semantic retrieval schema (384 dimensions).
-- Exact cosine scans are used for the small classroom corpus; B-tree indexes
-- support source and topic filtering without approximate-neighbor recall loss.

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS retrieval_embedding_profiles (
    id SMALLINT PRIMARY KEY CHECK (id = 1),
    provider VARCHAR(80) NOT NULL,
    model_name VARCHAR(255) NOT NULL,
    model_version VARCHAR(128) NOT NULL,
    embedding_dimension INTEGER NOT NULL CHECK (embedding_dimension = 384),
    library_version VARCHAR(80) NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS retrieval_ingestion_runs (
    id VARCHAR(36) PRIMARY KEY,
    provider VARCHAR(80) NOT NULL,
    model_name VARCHAR(255) NOT NULL,
    model_version VARCHAR(128) NOT NULL,
    embedding_dimension INTEGER NOT NULL,
    library_version VARCHAR(80) NOT NULL,
    status VARCHAR(20) NOT NULL,
    batch_size INTEGER NOT NULL,
    source_files JSONB NOT NULL,
    total_chunks INTEGER NOT NULL DEFAULT 0,
    embedded_chunks INTEGER NOT NULL DEFAULT 0,
    failed_chunks INTEGER NOT NULL DEFAULT 0,
    failed_items JSONB NOT NULL DEFAULT '[]'::jsonb,
    error_summary TEXT,
    started_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS research_chunks (
    id VARCHAR(36) PRIMARY KEY,
    source_key VARCHAR(100) NOT NULL,
    source_file VARCHAR(255) NOT NULL,
    source_sha256 VARCHAR(64) NOT NULL,
    document_title VARCHAR(512) NOT NULL,
    section VARCHAR(512) NOT NULL,
    page_start INTEGER NOT NULL,
    page_end INTEGER NOT NULL,
    chunk_index INTEGER NOT NULL,
    chunk_text TEXT NOT NULL,
    embedding VECTOR(384) NOT NULL,
    embedding_dimension INTEGER NOT NULL CHECK (embedding_dimension = 384),
    embedding_model_name VARCHAR(255) NOT NULL,
    embedding_model_version VARCHAR(128) NOT NULL,
    embedding_library_version VARCHAR(80) NOT NULL,
    ingestion_run_id VARCHAR(36) NOT NULL REFERENCES retrieval_ingestion_runs(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_research_chunk_source_revision_index
        UNIQUE (source_key, source_sha256, chunk_index)
);
CREATE INDEX IF NOT EXISTS ix_research_chunks_source_key ON research_chunks(source_key);

CREATE TABLE IF NOT EXISTS research_chunk_topics (
    chunk_id VARCHAR(36) NOT NULL REFERENCES research_chunks(id) ON DELETE CASCADE,
    topic VARCHAR(80) NOT NULL,
    PRIMARY KEY (chunk_id, topic)
);
CREATE INDEX IF NOT EXISTS ix_research_chunk_topics_topic_chunk
    ON research_chunk_topics(topic, chunk_id);

CREATE OR REPLACE FUNCTION enforce_retrieval_embedding_profile()
RETURNS trigger AS $$
DECLARE active_profile retrieval_embedding_profiles%ROWTYPE;
BEGIN
    SELECT * INTO active_profile
    FROM retrieval_embedding_profiles
    WHERE id = 1
    FOR SHARE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'retrieval embedding profile must be registered before inserting chunks';
    END IF;
    IF NEW.embedding_model_name <> active_profile.model_name
       OR NEW.embedding_model_version <> active_profile.model_version
       OR NEW.embedding_dimension <> active_profile.embedding_dimension
       OR NEW.embedding_library_version <> active_profile.library_version THEN
        RAISE EXCEPTION 'chunk embedding metadata does not match the active retrieval profile';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_research_chunks_embedding_profile ON research_chunks;
CREATE TRIGGER trg_research_chunks_embedding_profile
BEFORE INSERT OR UPDATE OF embedding, embedding_dimension, embedding_model_name,
     embedding_model_version, embedding_library_version
ON research_chunks
FOR EACH ROW EXECUTE FUNCTION enforce_retrieval_embedding_profile();
