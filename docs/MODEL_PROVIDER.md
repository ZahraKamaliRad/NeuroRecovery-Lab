# Model provider configuration

NeuroRecovery Lab calls the configured OpenAI-compatible model provider from FastAPI. Both Responses and Chat Completions APIs are supported when the selected model accepts JSON-object output. The browser sends the question, selected mode, optional retrieval filters, and any opted-in synthetic teaching case. The API key remains in the backend.

## Configure locally

In the repository root `.env` file, fill in your provider's key, base URL and model identifier.

```dotenv
LLM_API_KEY=
LLM_BASE_URL=
LLM_MODEL=
LLM_API_STYLE=chat_completions
LLM_REASONING_EFFORT=
LLM_TIMEOUT_SECONDS=90
LLM_MAX_RETRIES=3
LLM_RETRY_BACKOFF_SECONDS=5.0
LLM_MAX_TOKENS=4096
```

Use an API base URL reachable from the backend container. Select `responses` or `chat_completions` according to your provider's documentation. Leave the reasoning effort blank unless the chosen Responses model supports that parameter. The backend appends the corresponding API operation and validates the returned JSON object. Existing installations using legacy provider variables remain supported. When generic provider values are supplied, they take precedence.

The API returns sanitized errors. Retries cover timeouts, transport failures, HTTP 408, 409, 425, 429, and server errors, with exponential delays and support for numeric `Retry-After` values. Keep keys in the backend `.env` file. After changing provider settings in Docker, recreate the API service so it receives the updated environment.

## Modes

`POST /api/assistant/answer` accepts a query, mode (`general_knowledge`, `rag`, or `both`), optional `top_k` and `topics`, expected chunk IDs from the just-rendered Evidence Inspector, and an optional synthetic case context.

- **General Knowledge:** the backend does not invoke corpus retrieval. General claims are explicitly marked as not verified against the corpus.
- **RAG:** the backend retrieves the passages itself, compares their IDs to the UI's displayed IDs, and builds research answer text only from claims linked to allowed citations. If the corpus returns no passage, it does not ask the model to invent a source-based answer.
- **Both:** research claims and citations are separated from additional general knowledge.

Citation IDs use the stable chunk ID (`CIT-<chunk-id>`). Clicking one opens the exact retrieved excerpt; the excerpt links to its original corpus PDF. Claims without a valid source citation are marked unsupported. Conflicts need at least two corpus citation IDs to be returned as a cited conflict. Similarity/distance values rank semantic closeness and are not probabilities of correctness.

The API and prompts enforce an educational scope: no diagnosis, medication prescription, or autonomous individualized treatment selection. Synthetic case facts are labelled hypothetical and never passed off as research findings. Urgent-risk language triggers a fixed escalation notice directing users to local emergency services or a qualified clinician. The feature is not an emergency service or clinical decision-maker.

## API example

```json
{
  "query": "What does the evidence report about treatment retention?",
  "mode": "rag",
  "top_k": 6,
  "topics": ["treatment-retention"],
  "expected_chunk_ids": ["the-IDs-returned-by-retrieval-search"]
}
```

The frontend first calls `/api/retrieval/search`, renders those exact passages and locations in Evidence Inspector, then calls `/api/assistant/answer`. The server repeats retrieval and rejects the answer request with HTTP 409 if the displayed chunk IDs no longer match.

## Provider and tests

The `LLMProvider` protocol isolates the app from provider-specific HTTP details. Tests use a fake provider or `httpx.MockTransport` for both supported API styles.
