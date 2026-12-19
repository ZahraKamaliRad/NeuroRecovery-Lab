"""LangGraph workflow tests with mocked database, retrieval, and model adapters."""

import unittest
from datetime import date
from unittest.mock import patch

from fastapi import HTTPException
from pydantic import ValidationError

from backend.app.schemas.patient import PatientDossierResponse, PatientHistoryEventSchema
from backend.app.schemas.retrieval import RetrievalSearchResponse
from backend.app.schemas.workflow import WorkflowRequest, WorkflowStatus
from backend.app.services.workflow_service import classify_question, run_workflow


class FakeProvider:
    model = "test-deepseek"

    def __init__(self, payload):
        self.payload = payload
        self.calls = 0

    def complete_json(self, *, system_prompt, user_prompt):
        self.calls += 1
        self.last_prompt = (system_prompt, user_prompt)
        return self.payload


class NeverCallProvider(FakeProvider):
    def complete_json(self, **_kwargs):
        raise AssertionError("provider should not be called on this workflow route")


def make_dossier():
    return PatientDossierResponse.model_validate({
        "id": "P-001", "synthetic_name": "Case One", "age": 31, "gender": "woman",
        "occupation": "student", "primary_diagnosis": "Synthetic alcohol use disorder",
        "overall_severity": "moderate", "readiness_stage": "preparation",
        "brief_history_summary": "Synthetic case reports a recent return to alcohol use.",
        "synthetic_background": "Fictional teaching profile.", "social_context": "Fictional support network.",
        "living_situation": "Shared apartment", "family_history_summary": "Not reported",
        "legal_or_employment_risk": None, "suggested_research_questions": [],
        "is_synthetic": True, "synthetic_disclaimer": "Synthetic teaching case.",
        "substances": [], "triggers": [], "interventions": [], "latest_observation": None,
    })


def make_history():
    return [PatientHistoryEventSchema.model_validate({
        "id": "event-1", "patient_id": "P-001", "event_date": date(2025, 1, 3),
        "patient_age_at_event": 31, "event_type": "treatment", "title": "Entered counseling",
        "description": "Synthetic case began outpatient counseling.", "severity_level": "moderate",
        "source_of_information": "teaching_case", "is_synthetic": True,
    })]


def make_retrieval(*, scores=(0.72, 0.65)):
    results = []
    for index, score in enumerate(scores, start=1):
        results.append({
            "chunk_id": f"chunk-{index}", "citation_id": f"CIT-chunk-{index}",
            "source_key": "nida", "source_file": "podat-3rdEd-508.pdf",
            "source_url": "/api/retrieval/sources/podat-3rdEd-508.pdf",
            "document_title": "NIDA Principles", "section": f"Section {index}",
            "page_start": 12 + index, "page_end": 12 + index, "chunk_index": index,
            "chunk_text": f"Exact research passage {index} about treatment retention.",
            "topics": ["treatment-retention"], "cosine_distance": 1 - score, "similarity": score,
        })
    return RetrievalSearchResponse.model_validate({
        "query": "What does research say about treatment retention?", "results": results,
        "retrieval_settings": {
            "provider": "sentence-transformers", "model_name": "test-model", "model_version": "test-rev",
            "library_version": "5", "embedding_dimension": 384, "top_k": len(results),
            "topics": [], "corpus_chunk_count": 8,
        },
    })


def research_payload(ids=("CIT-chunk-1",)):
    return {
        "research_answer": "A study passage describes retention.",
        "claims": [{
            "text": "The cited passage describes treatment retention.",
            "basis": "published_research", "citation_ids": list(ids), "support_status": "supported",
        }],
    }


class TestLangGraphWorkflow(unittest.TestCase):
    def test_question_classifier_routes_history_research_comparison_and_unsupported(self):
        self.assertEqual(classify_question("What is the patient's history?"), "patient_history_lookup")
        self.assertEqual(classify_question("What does research say about treatment retention?"), "research_question")
        self.assertEqual(classify_question("Compare this patient's history with research on treatment retention."), "comparison")
        self.assertEqual(classify_question("What is the weather in Paris?"), "unsupported_request")

    def test_research_question_retrieves_and_returns_trace(self):
        provider = FakeProvider(research_payload())
        request = WorkflowRequest(query="What does research say about treatment retention?", mode="rag")
        with patch("backend.app.services.workflow_service.search_research_chunks", return_value=make_retrieval(scores=(0.72,))):
            result = run_workflow(None, request, provider=provider)
        self.assertEqual(result.status, WorkflowStatus.COMPLETE)
        self.assertEqual(result.question_type.value, "research_question")
        self.assertTrue(result.retrieval_used)
        self.assertEqual(result.research_evidence[0].chunk_text, "Exact research passage 1 about treatment retention.")
        nodes = [event.node for event in result.trace]
        for expected in ("validate_question", "classify_question", "decide_retrieval", "retrieve_research_chunks", "assess_evidence", "generate_answer", "validate_citations"):
            self.assertIn(expected, nodes)
        self.assertTrue(result.retrieval_reason)
        self.assertEqual(provider.calls, 1)

    def test_patient_history_lookup_uses_database_facts_without_retrieval(self):
        patient_fact_id = "PAT-P-001-SYNTHETIC"
        provider = FakeProvider({
            "patient_history_answer": "The selected record is synthetic.",
            "claims": [{
                "text": "P-001 is a fictional teaching case.", "basis": "synthetic_patient_fact",
                "citation_ids": [patient_fact_id], "support_status": "hypothetical",
            }],
        })
        request = WorkflowRequest(query="What is the patient's history and main diagnosis?", patient_id="P-001")
        with patch("backend.app.services.workflow_service.get_patient_dossier", return_value=make_dossier()), \
             patch("backend.app.services.workflow_service.get_patient_history", return_value=make_history()), \
             patch("backend.app.services.workflow_service.search_research_chunks") as retrieval:
            result = run_workflow(None, request, provider=provider)
        retrieval.assert_not_called()
        self.assertFalse(result.retrieval_used)
        self.assertEqual(result.source_mode.value, "patient_history")
        self.assertTrue(result.patient_history_answer)
        self.assertEqual(result.claims[0].basis, "synthetic_patient_fact")
        self.assertEqual(result.claims[0].citation_ids, [patient_fact_id])

    def test_case_and_research_comparison_keeps_facts_and_evidence_distinct(self):
        provider = FakeProvider({
            "patient_history_answer": "The synthetic case reports a recent return to use.",
            "research_answer": "A retrieved guideline discusses retention.",
            "claims": [
                {"text": "The case summary reports a recent return to alcohol use.", "basis": "synthetic_patient_fact", "citation_ids": ["PAT-P-001-SUMMARY-BRIEF_HISTORY"], "support_status": "hypothetical"},
                {"text": "The retrieved passage discusses treatment retention.", "basis": "published_research", "citation_ids": ["CIT-chunk-1"], "support_status": "supported"},
            ],
        })
        request = WorkflowRequest(
            query="Compare this patient's history with research on treatment retention.", patient_id="P-001", mode="both",
        )
        with patch("backend.app.services.workflow_service.get_patient_dossier", return_value=make_dossier()), \
             patch("backend.app.services.workflow_service.get_patient_history", return_value=make_history()), \
             patch("backend.app.services.workflow_service.search_research_chunks", return_value=make_retrieval(scores=(0.72,))):
            result = run_workflow(None, request, provider=provider)
        self.assertEqual(result.question_type.value, "comparison")
        self.assertEqual(result.source_mode.value, "both")
        self.assertTrue(result.retrieval_used)
        self.assertEqual({claim.basis for claim in result.claims}, {"synthetic_patient_fact", "published_research"})
        self.assertTrue(result.patient_history_answer)
        self.assertTrue(result.research_answer)

    def test_no_relevant_chunks_terminates_without_calling_model(self):
        provider = NeverCallProvider({})
        request = WorkflowRequest(query="What does research say about treatment retention?", mode="rag")
        with patch("backend.app.services.workflow_service.search_research_chunks", return_value=make_retrieval(scores=(0.1,))):
            result = run_workflow(None, request, provider=provider)
        self.assertEqual(result.evidence_coverage.value, "none")
        self.assertFalse(result.research_evidence)
        self.assertIn("No retrieved research passages", result.research_answer)
        self.assertEqual(provider.calls, 0)

    def test_both_mode_returns_separate_general_and_research_answers(self):
        payload = research_payload()
        payload["general_knowledge_answer"] = "General background on treatment retention."
        payload["claims"].append({
            "text": "General background on staying engaged in treatment.",
            "basis": "general_knowledge", "citation_ids": [], "support_status": "not_corpus_verified",
        })
        provider = FakeProvider(payload)
        request = WorkflowRequest(query="What does research say about treatment retention?", mode="both")
        with patch("backend.app.services.workflow_service.search_research_chunks", return_value=make_retrieval()):
            result = run_workflow(None, request, provider=provider)
        self.assertEqual(result.status, WorkflowStatus.COMPLETE)
        self.assertEqual(result.source_mode.value, "both")
        self.assertTrue(result.retrieval_used)
        self.assertTrue(result.general_knowledge_answer)
        self.assertTrue(result.research_answer)
        self.assertEqual(result.claims[0].citation_ids, ["CIT-chunk-1"])
        self.assertEqual(result.claims[1].citation_ids, [])
        self.assertIn("distinct general_knowledge_answer", provider.last_prompt[0])

    def test_both_mode_keeps_general_answer_when_no_evidence_meets_threshold(self):
        provider = FakeProvider({"general_knowledge_answer": "General background on treatment retention."})
        request = WorkflowRequest(query="What does research say about treatment retention?", mode="both")
        with patch("backend.app.services.workflow_service.search_research_chunks", return_value=make_retrieval(scores=(0.1,))):
            result = run_workflow(None, request, provider=provider)
        self.assertEqual(result.status, WorkflowStatus.COMPLETE)
        self.assertTrue(result.retrieval_used)
        self.assertFalse(result.research_evidence)
        self.assertEqual(result.evidence_coverage.value, "none")
        self.assertIn("No retrieved research passages", result.research_answer)
        self.assertTrue(result.general_knowledge_answer)
        self.assertEqual(provider.calls, 1)

    def test_rag_mode_excludes_general_knowledge_output(self):
        payload = research_payload()
        payload["general_knowledge_answer"] = "Unverified general information."
        payload["claims"].append({
            "text": "Unverified general information.", "basis": "general_knowledge",
            "citation_ids": [], "support_status": "not_corpus_verified",
        })
        request = WorkflowRequest(query="What does research say about treatment retention?", mode="rag")
        with patch("backend.app.services.workflow_service.search_research_chunks", return_value=make_retrieval()):
            result = run_workflow(None, request, provider=FakeProvider(payload))
        self.assertEqual(result.status, WorkflowStatus.COMPLETE)
        self.assertTrue(result.research_answer)
        self.assertIsNone(result.general_knowledge_answer)
        self.assertEqual([claim.basis for claim in result.claims], ["published_research"])

    def test_general_knowledge_mode_never_uses_retrieved_evidence(self):
        provider = FakeProvider({
            "general_knowledge_answer": "A general educational overview, without corpus sources.",
            "claims": [{
                "text": "This is unverified general knowledge.", "basis": "general_knowledge",
                "citation_ids": [], "support_status": "not_corpus_verified",
            }],
        })
        request = WorkflowRequest(query="What does research say about treatment retention?", mode="general_knowledge")
        with patch("backend.app.services.workflow_service.search_research_chunks") as retrieval:
            result = run_workflow(None, request, provider=provider)
        retrieval.assert_not_called()
        self.assertFalse(result.retrieval_used)
        self.assertFalse(result.research_evidence)
        self.assertEqual(result.source_mode.value, "general_knowledge")
        self.assertEqual(result.claims[0].basis, "general_knowledge")
        self.assertEqual(result.claims[0].citation_ids, [])

    def test_rag_returns_realistic_passage_and_only_valid_source_citations(self):
        provider = FakeProvider(research_payload(("CIT-chunk-1", "CIT-forged")))
        request = WorkflowRequest(query="What does research say about treatment retention?", mode="rag")
        retrieved = make_retrieval(scores=(0.74,))
        with patch("backend.app.services.workflow_service.search_research_chunks", return_value=retrieved):
            result = run_workflow(None, request, provider=provider)
        self.assertTrue(result.retrieval_used)
        self.assertEqual(result.research_evidence[0].chunk_id, "chunk-1")
        self.assertTrue(result.research_evidence[0].chunk_text)
        self.assertEqual(result.citations[0].citation_id, "CIT-chunk-1")
        self.assertEqual(result.claims[0].citation_ids, ["CIT-chunk-1"])
        self.assertTrue(result.citations[0].source_url.startswith("/api/retrieval/sources/"))

    def test_invalid_patient_id_returns_validation_trace(self):
        request = WorkflowRequest(query="What is the patient's history?", patient_id="P-999")
        missing = HTTPException(status_code=404, detail={"message": "Synthetic patient not found."})
        with patch("backend.app.services.workflow_service.get_patient_dossier", side_effect=missing):
            result = run_workflow(None, request, provider=NeverCallProvider({}))
        self.assertEqual(result.status, WorkflowStatus.INVALID_PATIENT)
        self.assertIn("validate_question", [event.node for event in result.trace])
        self.assertEqual(result.retrieval_used, False)

    def test_malformed_model_payload_returns_safe_error(self):
        provider = FakeProvider({"claims": [{"text": "bad enum", "basis": "unknown", "citation_ids": []}]})
        request = WorkflowRequest(query="What does research say about treatment retention?", mode="rag")
        with patch("backend.app.services.workflow_service.search_research_chunks", return_value=make_retrieval(scores=(0.7,))):
            result = run_workflow(None, request, provider=provider)
        self.assertEqual(result.status, WorkflowStatus.ERROR)
        self.assertIsNone(result.research_answer)
        self.assertIn("generate_answer", [event.node for event in result.trace])

    def test_fake_citations_are_removed_and_real_conflict_is_kept(self):
        provider = FakeProvider({
            "claims": [{
                "text": "An uncited claim.", "basis": "published_research", "citation_ids": ["CIT-forged"], "support_status": "supported",
            }],
            "conflicting_evidence": [{
                "description": "Two passages report different retention results.",
                "citation_ids": ["CIT-chunk-1", "CIT-chunk-2"],
            }],
        })
        request = WorkflowRequest(query="What does research say about treatment retention?", mode="rag")
        with patch("backend.app.services.workflow_service.search_research_chunks", return_value=make_retrieval(scores=(0.72, 0.65))):
            result = run_workflow(None, request, provider=provider)
        self.assertEqual(result.claims[0].support_status, "unsupported")
        self.assertEqual(result.claims[0].citation_ids, [])
        self.assertIn("An uncited claim.", result.unsupported_claims)
        self.assertEqual(len(result.conflicting_evidence), 1)
        self.assertEqual(result.conflicting_evidence[0].citation_ids, ["CIT-chunk-1", "CIT-chunk-2"])

    def test_unsupported_request_never_retrieves_or_calls_model(self):
        request = WorkflowRequest(query="What is the weather in Paris?")
        provider = NeverCallProvider({})
        with patch("backend.app.services.workflow_service.search_research_chunks") as retrieval:
            result = run_workflow(None, request, provider=provider)
        retrieval.assert_not_called()
        self.assertEqual(result.status, WorkflowStatus.UNSUPPORTED)
        self.assertFalse(result.retrieval_used)
        self.assertIn("decide_retrieval", [event.node for event in result.trace])
        self.assertIn("generate_answer", [event.node for event in result.trace])

    def test_request_schema_rejects_malformed_input_and_top_k(self):
        for payload in ({"query": "ab"}, {"query": "A valid research question", "top_k": 100}):
            with self.subTest(payload=payload), self.assertRaises(ValidationError):
                WorkflowRequest.model_validate(payload)


if __name__ == "__main__":
    unittest.main()
