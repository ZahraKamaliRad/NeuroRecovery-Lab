"""Opt-in live PostgreSQL/pgvector path; skipped for the SQLite-only offline setup."""

import unittest
from pathlib import Path

from sqlalchemy import func, select

from backend.app.database import SessionLocal, engine
from backend.app.models.retrieval import ResearchChunk, RetrievalEmbeddingProfile
from backend.app.schemas.workflow import WorkflowRequest
from backend.app.services.ingestion_service import DEFAULT_PAPERS_DIR, DOCUMENT_MANIFEST
from backend.app.services.retrieval_service import search_research_chunks
from backend.app.services.workflow_service import run_workflow


class CitationEchoProvider:
    model = "deterministic-test-provider"

    def __init__(self, citation_id: str):
        self.citation_id = citation_id

    def complete_json(self, *, system_prompt, user_prompt):
        return {
            "research_answer": "This test answer points to the retrieved passage.",
            "claims": [{
                "text": "The retrieved passage is presented as test evidence.",
                "basis": "published_research", "citation_ids": [self.citation_id],
                "support_status": "supported",
            }],
        }


class TestLiveRAGIntegration(unittest.TestCase):
    def test_real_pgvector_chunk_flows_through_answer_and_source_reference(self):
        if engine.dialect.name != "postgresql":
            self.skipTest("Live test requires PostgreSQL with pgvector; SQLite supports unit tests only.")
        with SessionLocal() as db:
            profile = db.get(RetrievalEmbeddingProfile, 1)
            count = db.scalar(select(func.count()).select_from(ResearchChunk)) or 0
            if profile is None or count == 0:
                self.skipTest("Ingest source PDFs first: python -m backend.retrieval_cli embed")

            query = "What research evidence describes treatment retention and ongoing care?"
            first = search_research_chunks(db, query=query, top_k=3)
            if not first.results:
                self.skipTest("The configured live corpus returned no passage for the integration query.")
            target = first.results[0]
            self.assertTrue(target.chunk_text.strip())
            self.assertIn(target.source_file, DOCUMENT_MANIFEST)
            self.assertTrue((DEFAULT_PAPERS_DIR / target.source_file).is_file())
            self.assertTrue(target.source_url.startswith("/api/retrieval/sources/"))

            result = run_workflow(
                db,
                WorkflowRequest(query=query, mode="rag", top_k=3),
                provider=CitationEchoProvider(target.citation_id),
            )
            self.assertTrue(result.retrieval_used)
            self.assertGreaterEqual(len(result.research_evidence), 1)
            returned_ids = {chunk.citation_id for chunk in result.research_evidence}
            self.assertEqual(result.claims[0].citation_ids, [target.citation_id])
            self.assertTrue(set(result.claims[0].citation_ids).issubset(returned_ids))
            self.assertEqual(result.citations[0].source_file, target.source_file)


if __name__ == "__main__":
    unittest.main()
