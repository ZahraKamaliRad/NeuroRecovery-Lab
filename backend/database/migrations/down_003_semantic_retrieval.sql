-- Remove NeuroRecovery semantic retrieval objects. Keep the shared vector extension.
DROP TRIGGER IF EXISTS trg_research_chunks_embedding_profile ON research_chunks;
DROP FUNCTION IF EXISTS enforce_retrieval_embedding_profile();
DROP TABLE IF EXISTS research_chunk_topics CASCADE;
DROP TABLE IF EXISTS research_chunks CASCADE;
DROP TABLE IF EXISTS retrieval_ingestion_runs CASCADE;
DROP TABLE IF EXISTS retrieval_embedding_profiles CASCADE;
