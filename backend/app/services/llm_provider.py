"""Backend-only client for OpenAI-compatible model providers."""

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
                "Set the API key for the configured backend model provider before requesting an answer.",
                503,
            )
        if not settings.DEEPSEEK_ENDPOINT.strip() or not self.model.strip():
            raise LLMProviderError(
                "DEEPSEEK_NOT_CONFIGURED",
                "Set the model provider base URL and model identifier before requesting an answer.",
                503,
            )
        api_style = settings.DEEPSEEK_API_STYLE
        if api_style == "responses":
            operation = "responses"
            payload = {
                "model": self.model,
                "instructions": system_prompt,
                "input": user_prompt,
                "text": {"format": {"type": "json_object"}},
                "max_output_tokens": settings.DEEPSEEK_MAX_TOKENS,
                "store": False,
                "stream": False,
            }
            if settings.DEEPSEEK_REASONING_EFFORT:
                payload["reasoning"] = {"effort": settings.DEEPSEEK_REASONING_EFFORT}
        elif api_style == "chat_completions":
            operation = "chat/completions"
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
        else:
            raise LLMProviderError(
                "DEEPSEEK_NOT_CONFIGURED",
                "The model provider API style must be responses or chat_completions.",
                503,
            )
        url = _endpoint_url(settings.DEEPSEEK_ENDPOINT, operation)
        owns_client = self._client is None
        client = self._client or httpx.Client(timeout=settings.DEEPSEEK_TIMEOUT_SECONDS)
        try:
            response = None
            attempts = max(0, settings.DEEPSEEK_MAX_RETRIES) + 1
            for attempt in range(attempts):
                try:
                    response = client.post(
                        url,
                        headers={
                            "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}",
                            "Content-Type": "application/json",
                        },
                        json=payload,
                        timeout=settings.DEEPSEEK_TIMEOUT_SECONDS,
                    )
                    if response.status_code in (408, 409, 425, 429) or response.status_code >= 500:
                        if attempt + 1 < attempts:
                            delay = settings.DEEPSEEK_RETRY_BACKOFF_SECONDS * (2 ** attempt)
                            retry_after = response.headers.get("Retry-After")
                            if retry_after:
                                try:
                                    delay = max(delay, min(float(retry_after), 120.0))
                                except ValueError:
                                    pass
                            time.sleep(delay)
                            continue
                    break
                except httpx.TransportError as exc:
                    if attempt + 1 >= attempts:
                        raise LLMProviderError(
                            "DEEPSEEK_CONNECTION_FAILED",
                            "The model provider could not be reached before the configured retry limit.",
                            504 if isinstance(exc, httpx.TimeoutException) else 502,
                        ) from exc
                    time.sleep(settings.DEEPSEEK_RETRY_BACKOFF_SECONDS * (2 ** attempt))

            if response is None:
                raise LLMProviderError("DEEPSEEK_CONNECTION_FAILED", "The model provider returned no response.")
            if response.is_error:
                code = "DEEPSEEK_RATE_LIMITED" if response.status_code == 429 else "DEEPSEEK_UPSTREAM_ERROR"
                status_code = 503 if response.status_code == 429 or response.status_code >= 500 else 502
                # Never reflect upstream bodies or headers; they may contain secrets or prompt content.
                raise LLMProviderError(code, f"Model provider request failed (HTTP {response.status_code}).", status_code)
            try:
                body = response.json()
                if api_style == "responses":
                    if body.get("status") not in (None, "completed") or body.get("error"):
                        raise ValueError("incomplete model response")
                    content = "".join(
                        part["text"]
                        for item in body["output"] if item.get("type") == "message"
                        for part in item["content"] if part.get("type") == "output_text"
                    )
                else:
                    choice = body["choices"][0]
                    content = choice["message"]["content"]
                    if choice.get("finish_reason") == "length":
                        raise ValueError("truncated JSON response")
                parsed = json.loads(content)
                if not isinstance(parsed, dict):
                    raise ValueError("response must be a JSON object")
                return parsed
            except (ValueError, KeyError, IndexError, TypeError, AttributeError) as exc:
                raise LLMProviderError(
                    "DEEPSEEK_INVALID_RESPONSE",
                    "The model provider returned an empty, truncated, or invalid JSON response.",
                    502,
                ) from exc
        finally:
            if owns_client:
                client.close()


def get_llm_provider() -> LLMProvider:
    """Provider factory; alternatives can implement the same protocol."""
    return DeepSeekProvider()


def _endpoint_url(configured_url: str, operation: str) -> str:
    """Accept an API base URL or the complete URL for the selected operation."""
    parsed = urlsplit(configured_url.strip().rstrip("/"))
    path = parsed.path.rstrip("/")
    endpoint_path = path if path.endswith(f"/{operation}") else f"{path or '/v1'}/{operation}"
    return urlunsplit((parsed.scheme, parsed.netloc, endpoint_path, parsed.query, parsed.fragment))

