"""Backend-only provider interface and AvalAI OpenAI-compatible DeepSeek client."""

from __future__ import annotations

import json
import time
from typing import Protocol
from urllib.parse import urlsplit, urlunsplit

import httpx

from backend.app.config import settings


class LLMProviderError(RuntimeError):
    def __init__(self, code: str, message: str, status_code: int = 502):
        super().__init__(message)
        self.code = code
        self.status_code = status_code


class LLMProvider(Protocol):
    model: str

    def complete_json(self, *, system_prompt: str, user_prompt: str) -> dict:
        """Return a JSON object from the configured language model."""


class DeepSeekProvider:
    def __init__(self, *, client: httpx.Client | None = None):
        self.model = settings.DEEPSEEK_MODEL
        self._client = client

    def complete_json(self, *, system_prompt: str, user_prompt: str) -> dict:
        if not settings.DEEPSEEK_API_KEY.strip():
            raise LLMProviderError(
                "DEEPSEEK_NOT_CONFIGURED",
                "Set AVALAI_API_KEY in the backend environment before requesting an answer.",
                503,
            )
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": {"type": "json_object"},
            "max_tokens": settings.DEEPSEEK_MAX_TOKENS,
            "stream": False,
        }
        owns_client = self._client is None
        client = self._client or httpx.Client(timeout=settings.DEEPSEEK_TIMEOUT_SECONDS)
        try:
            response = None
            attempts = max(0, settings.DEEPSEEK_MAX_RETRIES) + 1
            for attempt in range(attempts):
                try:
                    response = client.post(
                        _chat_completions_url(settings.DEEPSEEK_ENDPOINT),
                        headers={
                            "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}",
                            "Content-Type": "application/json",
                        },
                        json=payload,
                        timeout=settings.DEEPSEEK_TIMEOUT_SECONDS,
                    )
                    if response.status_code in (408, 429) or response.status_code >= 500:
                        if attempt + 1 < attempts:
                            time.sleep(settings.DEEPSEEK_RETRY_BACKOFF_SECONDS * (2 ** attempt))
                            continue
                    break
                except (httpx.TimeoutException, httpx.NetworkError) as exc:
                    if attempt + 1 >= attempts:
                        raise LLMProviderError(
                            "DEEPSEEK_CONNECTION_FAILED",
                            "DeepSeek could not be reached before the configured retry limit.",
                            504 if isinstance(exc, httpx.TimeoutException) else 502,
                        ) from exc
                    time.sleep(settings.DEEPSEEK_RETRY_BACKOFF_SECONDS * (2 ** attempt))

            if response is None:
                raise LLMProviderError("DEEPSEEK_CONNECTION_FAILED", "DeepSeek returned no response.")
            if response.is_error:
                code = "DEEPSEEK_RATE_LIMITED" if response.status_code == 429 else "DEEPSEEK_UPSTREAM_ERROR"
                status_code = 503 if response.status_code == 429 or response.status_code >= 500 else 502
                # Never reflect upstream bodies or headers; they may contain secrets or prompt content.
                raise LLMProviderError(code, f"DeepSeek request failed (HTTP {response.status_code}).", status_code)
            try:
                body = response.json()
                choice = body["choices"][0]
                content = choice["message"]["content"]
                if choice.get("finish_reason") == "length":
                    raise ValueError("truncated JSON response")
                parsed = json.loads(content)
                if not isinstance(parsed, dict):
                    raise ValueError("response must be a JSON object")
                return parsed
            except (ValueError, KeyError, IndexError, TypeError) as exc:
                raise LLMProviderError(
                    "DEEPSEEK_INVALID_RESPONSE",
                    "DeepSeek returned an empty, truncated, or invalid JSON response.",
                    502,
                ) from exc
        finally:
            if owns_client:
                client.close()


def get_llm_provider() -> LLMProvider:
    """Provider factory; alternatives can implement the same protocol."""
    return DeepSeekProvider()


def _chat_completions_url(configured_url: str) -> str:
    """Accept an API base URL such as /v1 or an already complete endpoint URL."""
    parsed = urlsplit(configured_url.strip().rstrip("/"))
    path = parsed.path.rstrip("/")
    if path.endswith("/chat/completions"):
        endpoint_path = path
    elif path.endswith("/v1"):
        endpoint_path = path + "/chat/completions"
    elif not path:
        endpoint_path = "/v1/chat/completions"
    else:
        endpoint_path = path + "/chat/completions"
    return urlunsplit((parsed.scheme, parsed.netloc, endpoint_path, parsed.query, parsed.fragment))

