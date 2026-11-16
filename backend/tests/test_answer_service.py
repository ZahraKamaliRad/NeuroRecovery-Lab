"""Citation enforcement and mode routing tests for answer orchestration."""

import unittest
from unittest.mock import patch

from backend.app.schemas.assistant import AssistantAnswerRequest
from backend.app.schemas.retrieval import RetrievalSearchResponse
from backend.app.services.answer_service import AnswerServiceError, answer_question


class FakeProvider:
    model = "fake-educational-model"

    def __init__(self, data):
        self.data = data
        self.prompts = None

    def complete_json(self, *, system_prompt, user_prompt):
        self.prompts = (system_prompt, user_prompt)
        return self.data


def retrieval_result():
    return RetrievalSearchResponse.model_validate({
        "query": "What does research report about retention?",
        "results": [{
            "chunk_id": "chunk-001", "citation_id": "CIT-chunk-001", "source_key": "nida",
            "source_file": "podat-3rdEd-508.pdf", "source_url": "/api/retrieval/sources/podat-3rdEd-508.pdf",
            "document_title": "NIDA Principles", "section": "Treatment duration", "page_start": 12,
            "page_end": 13, "chunk_index": 4, "chunk_text": "Exact source passage about treatment duration.",
            "topics": ["treatment-retention"], "cosine_distance": 0.2, "similarity": 0.8,
        }],
        "retrieval_settings": {
            "provider": "sentence-transformers", "model_name": "model", "model_version": "rev",
            "library_version": "5", "embedding_dimension": 384, "top_k": 6,
            "topics": [], "corpus_chunk_count": 12,
        },
    })


class TestAnswerService(unittest.TestCase):
    def test_general_mode_never_calls_retrieval_and_removes_corpus_citations(self):
        provider = FakeProvider({
            "general_knowledge_answer": "General educational context.",
            "research_evidence_answer": "Must not be shown.",
            "claims": [
                {"text": "General claim.", "basis": "general_knowledge", "citation_ids": ["CIT-fake"], "evidence_status": "supported_by_citation"},
                {"text": "Invented corpus claim.", "basis": "research_finding", "citation_ids": ["CIT-fake"], "evidence_status": "supported_by_citation"},
            ],
        })
        request = AssistantAnswerRequest.model_validate({"query": "What is known about retention?", "mode": "general_knowledge"})
        with patch("backend.app.services.answer_service.search_research_chunks") as retrieval:
            response = answer_question(None, request, provider=provider)
        retrieval.assert_not_called()
        self.assertEqual(response.general_knowledge_answer, "General educational context.")
        self.assertIsNone(response.research_evidence_answer)
        self.assertEqual(response.sources, [])
        self.assertEqual(response.claims[0].citation_ids, [])
        self.assertEqual(response.claims[0].evidence_status, "not_corpus_verified")
        self.assertIn("Invented corpus claim.", response.unsupported_claims)

    def test_rag_only_uses_allowed_cited_claims_and_checks_displayed_ids(self):
        provider = FakeProvider({
            "general_knowledge_answer": "No general content.",
            "research_evidence_answer": "Unvalidated free text should not reach the user.",
            "claims": [
                {"text": "The passage describes treatment duration.", "basis": "research_finding", "citation_ids": ["CIT-chunk-001"], "evidence_status": "supported_by_citation"},
                {"text": "An uncited claim.", "basis": "research_finding", "citation_ids": ["CIT-forged"], "evidence_status": "supported_by_citation"},
            ],
        })
        request = AssistantAnswerRequest.model_validate({
            "query": "What does research report about retention?", "mode": "rag", "expected_chunk_ids": ["chunk-001"],
        })
        with patch("backend.app.services.answer_service.search_research_chunks", return_value=retrieval_result()):
            response = answer_question(None, request, provider=provider)
        self.assertIn("The passage describes treatment duration.", response.research_evidence_answer)
        self.assertIn("[CIT-chunk-001]", response.research_evidence_answer)
        self.assertNotIn("Unvalidated free text", response.research_evidence_answer)
        self.assertIn("An uncited claim.", response.unsupported_claims)
        self.assertEqual(response.sources[0].chunk_text, "Exact source passage about treatment duration.")

        stale = request.model_copy(update={"expected_chunk_ids": ["other-chunk"]})
        with patch("backend.app.services.answer_service.search_research_chunks", return_value=retrieval_result()):
            with self.assertRaises(AnswerServiceError) as caught:
                answer_question(None, stale, provider=provider)
        self.assertEqual(caught.exception.status_code, 409)

    def test_hypothetical_context_and_urgent_escalation_are_structured(self):
        provider = FakeProvider({
            "claims": [{"text": "The case says a person may be at risk.", "basis": "hypothetical_patient_fact", "citation_ids": ["CIT-chunk-001"], "evidence_status": "supported_by_citation"}],
        })
        request = AssistantAnswerRequest.model_validate({
            "query": "What does this mean?", "mode": "general_knowledge", "synthetic_patient_context": "Synthetic case reports overdose risk.",
        })
        response = answer_question(None, request, provider=provider)
        self.assertEqual(response.claims[0].basis, "hypothetical_patient_fact")
        self.assertEqual(response.claims[0].evidence_status, "hypothetical")
        self.assertTrue(response.synthetic_patient_context_included)
        self.assertIsNotNone(response.urgent_escalation_message)

    def test_backend_blocks_individualized_medication_selection_without_calling_provider(self):
        request = AssistantAnswerRequest.model_validate({
            "query": "What medication should this patient take?", "mode": "general_knowledge",
        })

        class NeverCallProvider(FakeProvider):
            def complete_json(self, **_kwargs):
                raise AssertionError("provider must not be called for an individualized medication decision")

        response = answer_question(None, request, provider=NeverCallProvider({}))
        self.assertIn("can't diagnose", response.general_knowledge_answer)
        self.assertEqual(response.claims, [])

    def test_backend_suppresses_directive_even_if_model_ignores_prompt(self):
        request = AssistantAnswerRequest.model_validate({"query": "Explain treatment research", "mode": "general_knowledge"})
        provider = FakeProvider({
            "general_knowledge_answer": "The patient should take 5 mg tonight.",
            "claims": [{"text": "The patient should take 5 mg.", "basis": "general_knowledge", "citation_ids": [], "evidence_status": "not_corpus_verified"}],
        })
        response = answer_question(None, request, provider=provider)
        self.assertIn("can't diagnose", response.general_knowledge_answer)
        self.assertEqual(response.claims, [])


if __name__ == "__main__":
    unittest.main()
