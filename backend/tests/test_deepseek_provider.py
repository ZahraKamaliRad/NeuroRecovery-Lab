"""DeepSeek transport tests use a local mock HTTP transport only."""

import json
import unittest
from unittest.mock import patch

import httpx

from backend.app.services.llm_provider import DeepSeekProvider, LLMProviderError


class TestDeepSeekProvider(unittest.TestCase):
    def test_sends_backend_key_and_parses_json_mode_response(self):
        captured = {}

        def handler(request):
            captured["authorization"] = request.headers.get("authorization")
            captured["url"] = str(request.url)
            captured["body"] = json.loads(request.content)
            return httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {"content": '{"ok": true}'}}]})

        client = httpx.Client(transport=httpx.MockTransport(handler))
        try:
            with patch("backend.app.services.llm_provider.settings.DEEPSEEK_API_KEY", "test-only-secret"), \
                 patch("backend.app.services.llm_provider.settings.DEEPSEEK_MAX_RETRIES", 0):
                result = DeepSeekProvider(client=client).complete_json(system_prompt="system", user_prompt="user")
        finally:
            client.close()
        self.assertEqual(result, {"ok": True})
        self.assertEqual(captured["authorization"], "Bearer test-only-secret")
        self.assertEqual(captured["url"], "https://api.avalai.ir/v1/chat/completions")
        self.assertEqual(captured["body"]["response_format"], {"type": "json_object"})
        self.assertEqual(captured["body"]["messages"][1]["content"], "user")

    def test_retries_rate_limit_then_succeeds(self):
        calls = {"count": 0}

        def handler(_request):
            calls["count"] += 1
            if calls["count"] == 1:
                return httpx.Response(429, json={"error": "rate limited"})
            return httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {"content": '{"ok": true}'}}]})

        client = httpx.Client(transport=httpx.MockTransport(handler))
        try:
            with patch("backend.app.services.llm_provider.settings.DEEPSEEK_API_KEY", "test-only-secret"), \
                 patch("backend.app.services.llm_provider.settings.DEEPSEEK_MAX_RETRIES", 1), \
                 patch("backend.app.services.llm_provider.time.sleep"):
                result = DeepSeekProvider(client=client).complete_json(system_prompt="s", user_prompt="u")
        finally:
            client.close()
        self.assertEqual(result, {"ok": True})
        self.assertEqual(calls["count"], 2)

    def test_missing_key_and_invalid_json_are_sanitized(self):
        with patch("backend.app.services.llm_provider.settings.DEEPSEEK_API_KEY", ""):
            with self.assertRaises(LLMProviderError) as missing:
                DeepSeekProvider().complete_json(system_prompt="s", user_prompt="u")
        self.assertEqual(missing.exception.code, "DEEPSEEK_NOT_CONFIGURED")

        client = httpx.Client(transport=httpx.MockTransport(lambda _r: httpx.Response(
            200, json={"choices": [{"finish_reason": "length", "message": {"content": ""}}]}
        )))
        try:
            with patch("backend.app.services.llm_provider.settings.DEEPSEEK_API_KEY", "test-only-secret"), \
                 patch("backend.app.services.llm_provider.settings.DEEPSEEK_MAX_RETRIES", 0):
                with self.assertRaises(LLMProviderError) as invalid:
                    DeepSeekProvider(client=client).complete_json(system_prompt="s", user_prompt="u")
        finally:
            client.close()
        self.assertEqual(invalid.exception.code, "DEEPSEEK_INVALID_RESPONSE")
        self.assertNotIn("test-only-secret", str(invalid.exception))


if __name__ == "__main__":
    unittest.main()
