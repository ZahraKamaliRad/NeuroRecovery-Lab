"""API contract tests for the semantic retrieval route and request schema."""

import unittest
from unittest.mock import patch

from fastapi import FastAPI, HTTPException
from pydantic import ValidationError

from backend.app.routers.retrieval import post_retrieval_search, router
from backend.app.schemas.retrieval import RetrievalSearchRequest, RetrievalSearchResponse
from backend.app.services.retrieval_service import RetrievalServiceError


class TestRetrievalAPI(unittest.TestCase):
    def test_search_returns_exact_passage_metadata_and_settings(self):
        request_body = {
            "query": "How does treatment retention affect recovery?",
            "top_k": 5,
            "topics": [" treatment-retention "],
        }
        expected = RetrievalSearchResponse.model_validate(
            {
                "query": request_body["query"],
                "results": [
                    {
                        "chunk_id": "chunk-001",
                        "source_key": "nida_podat_3rd_2018",
                        "source_file": "podat-3rdEd-508.pdf",
                        "document_title": "NIDA Principles of Drug Addiction Treatment",
                        "section": "Principle 5: Adequate Duration",
                        "page_start": 12,
                        "page_end": 12,
                        "chunk_index": 34,
                        "chunk_text": "A complete extracted passage from the source PDF.",
                        "topics": ["addiction-treatment", "treatment-retention"],
                        "cosine_distance": 0.21,
                        "similarity": 0.79,
                    }
                ],
                "retrieval_settings": {
                    "provider": "sentence-transformers",
                    "model_name": "sentence-transformers/all-MiniLM-L6-v2",
                    "model_version": "a" * 40,
                    "library_version": "5.1.0",
                    "embedding_dimension": 384,
                    "top_k": 5,
                    "topics": ["treatment-retention"],
                    "corpus_chunk_count": 600,
                },
            }
        )
        payload = RetrievalSearchRequest.model_validate(request_body)

        with patch(
            "backend.app.routers.retrieval.search_research_chunks",
            return_value=expected,
        ) as search:
            response = post_retrieval_search(payload=payload, db=None)

        self.assertEqual(response.results[0].chunk_text, expected.results[0].chunk_text)
        self.assertEqual(response.results[0].document_title, expected.results[0].document_title)
        self.assertEqual(response.results[0].section, expected.results[0].section)
        self.assertEqual(response.results[0].page_start, 12)
        self.assertEqual(response.results[0].chunk_id, "chunk-001")
        self.assertEqual(response.results[0].cosine_distance, 0.21)
        self.assertIn("not probabilities", response.score_interpretation)
        search.assert_called_once_with(
            None,
            query=request_body["query"],
            top_k=5,
            topics=["treatment-retention"],
        )

    def test_rejects_blank_short_and_overlong_queries(self):
        for query in ("  ", "ab", "x" * 2001):
            with self.subTest(query_length=len(query)):
                with self.assertRaises(ValidationError):
                    RetrievalSearchRequest.model_validate({"query": query})

    def test_rejects_top_k_outside_configured_bounds(self):
        for top_k in (0, 26):
            with self.subTest(top_k=top_k):
                with self.assertRaises(ValidationError):
                    RetrievalSearchRequest.model_validate(
                        {"query": "a valid question", "top_k": top_k}
                    )

    def test_service_errors_are_mapped_to_http_errors(self):
        payload = RetrievalSearchRequest.model_validate({"query": "a valid question"})
        failure = RetrievalServiceError("POSTGRESQL_REQUIRED", "PostgreSQL required", 503)
        with patch(
            "backend.app.routers.retrieval.search_research_chunks",
            side_effect=failure,
        ):
            with self.assertRaises(HTTPException) as caught:
                post_retrieval_search(payload=payload, db=None)
        self.assertEqual(caught.exception.status_code, 503)
        self.assertEqual(caught.exception.detail["code"], "POSTGRESQL_REQUIRED")

    def test_openapi_lists_retrieval_endpoint(self):
        app = FastAPI()
        app.include_router(router, prefix="/api")
        self.assertIn("/api/retrieval/search", app.openapi()["paths"])


if __name__ == "__main__":
    unittest.main()
