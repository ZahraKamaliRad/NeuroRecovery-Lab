# Model provider integration

NeuroRecovery Lab calls the configured model through GapGPT's OpenAI-compatible Responses API or AvalAI's Chat Completions API from FastAPI only. The browser sends the question, selected mode, optional retrieval filters, and (when opted in) a clearly labelled synthetic teaching-case summary. The model API key stays in the backend.

## Configure locally

For GapGPT, add these values to the repository root `.env` file. Replace the blank key with your own GapGPT API key:

```dotenv
GAPGPT_API_KEY=
GAPGPT_ENDPOINT=https://api.gapgpt.ir/v1
MODEL_NAME=gpt-4o-mini
GAPGPT_API_STYLE=responses
GAPGPT_REASONING_EFFORT=none
GAPGPT_TIMEOUT_SECONDS=90
GAPGPT_MAX_RETRIES=3
GAPGPT_RETRY_BACKOFF_SECONDS=5.0
GAPGPT_MAX_TOKENS=4096
```

The backend sends requests to `https://api.gapgpt.ir/v1/responses`, with the configured model ID and reasoning effort. It reads the returned text and validates the expected JSON object. To use the previous AvalAI integration, clear `GAPGPT_API_KEY` and `GAPGPT_ENDPOINT`, set `DEEPSEEK_API_STYLE=chat_completions`, `AVALAI_ENDPOINT=https://api.avalai.ir/v1`, `DEEPSEEK_MODEL=deepseek-v4.1-flash`, and provide your AvalAI key in `AVALAI_API_KEY`.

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
