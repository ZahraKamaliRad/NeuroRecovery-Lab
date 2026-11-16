"""Request and route contract tests for educational answers."""

import unittest
from unittest.mock import patch

from fastapi import FastAPI, HTTPException
from pydantic import ValidationError

from backend.app.routers.assistant import post_answer, router
from backend.app.schemas.assistant import AssistantAnswerRequest, AssistantAnswerResponse
from backend.app.services.answer_service import AnswerServiceError


class TestAssistantAPI(unittest.TestCase):
    def test_validated_request_supports_explicit_modes_and_filters(self):
        request = AssistantAnswerRequest.model_validate({
            "query": "  What does research report about retention?  ",
            "mode": "both", "top_k": 4, "topics": [" Alcohol ", "alcohol"],
            "expected_chunk_ids": ["chunk-1"],
        })
        self.assertEqual(request.query, "What does research report about retention?")
        self.assertEqual(request.mode.value, "both")
        self.assertEqual(request.topics, ["alcohol"])

    def test_general_mode_rejects_chunk_ids_and_invalid_top_k(self):
        with self.assertRaises(ValidationError):
            AssistantAnswerRequest.model_validate({
                "query": "A valid educational question", "mode": "general_knowledge",
                "expected_chunk_ids": ["chunk-1"],
            })
        with self.assertRaises(ValidationError):
            AssistantAnswerRequest.model_validate({"query": "A valid educational question", "top_k": 0})

    def test_route_returns_structured_response_and_maps_service_errors(self):
        payload = AssistantAnswerRequest.model_validate({"query": "A valid educational question", "mode": "general_knowledge"})
        expected = AssistantAnswerResponse.model_validate({
            "mode": "general_knowledge", "query": payload.query, "model": "deepseek-flash",
            "general_knowledge_answer": "Educational answer.",
        })
        with patch("backend.app.routers.assistant.answer_question", return_value=expected):
            self.assertEqual(post_answer(payload=payload, db=None), expected)
        failure = AnswerServiceError("DEEPSEEK_NOT_CONFIGURED", "Configure the backend key.", 503)
        with patch("backend.app.routers.assistant.answer_question", side_effect=failure):
            with self.assertRaises(HTTPException) as caught:
                post_answer(payload=payload, db=None)
        self.assertEqual(caught.exception.status_code, 503)
        self.assertEqual(caught.exception.detail["code"], "DEEPSEEK_NOT_CONFIGURED")

    def test_openapi_lists_answer_endpoint(self):
        app = FastAPI()
        app.include_router(router, prefix="/api")
        self.assertIn("/api/assistant/answer", app.openapi()["paths"])


if __name__ == "__main__":
    unittest.main()
