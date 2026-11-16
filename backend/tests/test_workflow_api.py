"""API tests for graph execution and streamed execution traces."""

import json
import unittest
from unittest.mock import patch

from fastapi import FastAPI, HTTPException

from backend.app.routers.orchestration import router, run_orchestration, stream_orchestration, workflow_event_stream
from backend.app.schemas.workflow import (
    EvidenceCoverage,
    ExecutionEvent,
    WorkflowMode,
    WorkflowQuestionType,
    WorkflowRequest,
    WorkflowResponse,
    WorkflowSourceMode,
    WorkflowState,
    WorkflowStatus,
)


def sample_response():
    return WorkflowResponse(
        request_id="req-test", status=WorkflowStatus.COMPLETE,
        query="What does research say about treatment retention?", mode=WorkflowMode.RAG,
        question_type=WorkflowQuestionType.RESEARCH_QUESTION,
        source_mode=WorkflowSourceMode.RESEARCH, retrieval_used=True,
        retrieval_reason="Research intent selected retrieval.",
        evidence_coverage=EvidenceCoverage.PARTIAL,
        evidence_assessment="One chunk met the relevance threshold.",
        trace=[ExecutionEvent(node="retrieve_research_chunks", status="completed", reason="Retrieved 1 chunk.")],
    )


class TestWorkflowAPI(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(router, prefix="/api")

    def test_run_endpoint_returns_structured_trace_response(self):
        request = WorkflowRequest(query="What does research say about treatment retention?", mode="rag")
        with patch("backend.app.routers.orchestration.run_workflow", return_value=sample_response()):
            result = run_orchestration(request, db=None, current_user=None)
        self.assertTrue(result.retrieval_used)
        self.assertEqual(result.trace[0].node, "retrieve_research_chunks")

    def test_run_endpoint_returns_sanitized_failure(self):
        request = WorkflowRequest(query="What does research say about treatment retention?", mode="rag")
        with patch("backend.app.routers.orchestration.run_workflow", side_effect=ValueError("private provider detail")):
            with self.assertRaises(HTTPException) as caught:
                run_orchestration(request, db=None, current_user=None)
        self.assertEqual(caught.exception.status_code, 500)
        self.assertNotIn("private provider detail", caught.exception.detail)

    def test_stream_endpoint_emits_progress_before_final_answer(self):
        states = [
            WorkflowState(query="a research question", request_id="req-stream", last_node="retrieve_research_chunks",
                          retrieval_needed=True, retrieval_reason="Research query", trace=[ExecutionEvent(
                              node="retrieve_research_chunks", status="completed", reason="Retrieved 1 chunk.")]),
            WorkflowState(query="a research question", request_id="req-stream", last_node="validate_citations",
                          retrieval_needed=True, retrieval_reason="Research query", trace=[ExecutionEvent(
                              node="validate_citations", status="completed", reason="Validated citations.")]),
        ]

        class FakeSession:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return None

        with patch("backend.app.routers.orchestration.SessionLocal", return_value=FakeSession()), \
             patch("backend.app.routers.orchestration.iter_workflow_states", return_value=iter(states)), \
             patch("backend.app.routers.orchestration.workflow_response_from_state", return_value=sample_response()):
            response = stream_orchestration(WorkflowRequest(query="a research question"), db=None, current_user=None)
            self.assertEqual(response.media_type, "text/event-stream")
            content = "".join(workflow_event_stream(WorkflowRequest(query="a research question")))
        events = [json.loads(block[6:]) for block in content.split("\n\n") if block.startswith("data: ")]
        self.assertEqual(events[0]["type"], "progress")
        self.assertEqual(events[0]["node"], "retrieve_research_chunks")
        self.assertEqual(events[-1]["type"], "complete")

    def test_openapi_exposes_both_trace_api_routes(self):
        paths = self.app.openapi()["paths"]
        self.assertIn("/api/orchestration/run", paths)
        self.assertIn("/api/orchestration/stream", paths)


if __name__ == "__main__":
    unittest.main()
