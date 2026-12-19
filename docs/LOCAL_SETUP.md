# Local setup and classroom run

This repository is an educational demonstration. Patient records are fictional; the software is not clinically validated and is not for care decisions.

## Recommended: Docker Compose

Prerequisites: Docker Desktop with Compose v2 and internet access for image, Python dependency, and embedding model downloads. The first build can take several minutes because `sentence-transformers` and its CPU runtime are large.

1. Copy `.env.example` to `.env`. Set a local PostgreSQL password and a long random `SESSION_SECRET_KEY`. The external database port defaults to 5433 in the sample. Keep provider keys and Google client secrets only in this file or a secret manager. Do not commit `.env`.
2. For a live Google sign-in, create a Google OAuth Web application and add `http://127.0.0.1:8000/api/auth/callback` as an authorized redirect URI. Set `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`. Without those values the rest of the app can run, but Google sign-in cannot.
3. For generated answers fill in `LLM_API_KEY`, `LLM_BASE_URL` and `LLM_MODEL` for your preferred OpenAI-compatible provider. Set `LLM_API_STYLE` according to its supported API (see [model provider configuration](MODEL_PROVIDER.md)). Embedding uses the configured sentence-transformers model and may download it on first use. The default model revision is pinned to an immutable Hugging Face commit for repeatable ingestion.
4. For RAG and Both mode, obtain the source PDFs using the [corpus guide](../data/papers/README.md) before the build. Start all services with `docker compose up --build -d`.
5. Open `http://127.0.0.1:3000`. API docs: `http://127.0.0.1:8000/docs`; health: `http://127.0.0.1:8000/api/health`.
6. In a second terminal, ingest the PDFs once using `docker compose exec api python -m backend.retrieval_cli embed`. Wait for `Ingestion status: completed`, then check health for `retrieval_corpus_ready: true`. If you only need general model knowledge, ingestion is optional.
7. Stop with `docker compose down`. The named `neurorecovery_pgdata` volume preserves data. For a clean reset, `docker compose down -v` deletes that local database volume and all its data.

Compose runs Alembic migrations before starting the API. PostgreSQL failure is fatal in Compose; it cannot quietly switch to SQLite. The source PDFs in `data/papers/` are baked into the API image.

Docker persists the embedding model cache in `data/embedding-cache/`. After the configured immutable model revision has been downloaded into that cache, `HF_HUB_OFFLINE=1` in `.env` allows local model loading without an external connection. Set it to `0` before downloading a new revision. Cache files are excluded from Git and Docker image builds.

### Rebuild corpus or evaluate

After changing the PDFs/model profile, run `docker compose exec api python -m backend.retrieval_cli embed --rebuild` only when the existing embedding profile differs and you intend to replace the corpus. Search without generation: `docker compose exec api python -m backend.retrieval_cli query "What does the Cochrane review say about alcohol use disorder?"`. Run the same three predefined questions in all modes and write a live behavior report with `docker compose exec api python -m backend.mode_evaluation --output reports/mode-evaluation-latest.json`. This makes 9 model calls and may incur provider charges. It measures execution behavior, not factual correctness.

## Native Python alternative

Requires Python 3.12, PostgreSQL 16 with pgvector, and a working C/C++/PyTorch runtime compatible with sentence-transformers. Install `backend/requirements.txt` into a virtual environment. Copy `.env.example` to `.env`; set `POSTGRES_HOST=localhost` and a valid `DATABASE_URL`. Run migrations from the repository root with `python -m alembic -c backend/alembic.ini upgrade head`, then start `python backend/run.py`. Serve the frontend directory on port 3000 (for example `python -m http.server 3000 --directory frontend`). Ingest with `python -m backend.retrieval_cli embed`.

SQLite fallback is intentionally available for offline patient-browsing and unit tests (`ALLOW_SQLITE_FALLBACK=true`); SQLite does not support pgvector retrieval or the complete question path. Set it to `false` to require PostgreSQL.

## Environment variables

| Variable | Purpose | Required for |
|---|---|---|
| `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | PostgreSQL connection settings | Persistent app and retrieval |
| `DATABASE_URL` | Optional SQLAlchemy URL that overrides the individual connection fields | Native setup. URL-encode special characters in username/password. Compose builds a service-host URL |
| `ALLOW_SQLITE_FALLBACK` | Use offline SQLite if PostgreSQL is unavailable | Development only; Compose sets false |
| `APP_ENV`, `LOG_LEVEL` | Runtime mode and server log verbosity | Always |
| `SESSION_SECRET_KEY`, `SESSION_COOKIE_NAME`, `SESSION_COOKIE_AGE_SECS` | Signed session cookie settings | Auth; replace sample key |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI` | Google OAuth configuration | Google sign-in |
| `FRONTEND_URL` | Post-authentication redirect destination | OAuth |
| `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_STYLE`, `LLM_REASONING_EFFORT`, `LLM_TIMEOUT_SECONDS`, `LLM_MAX_RETRIES`, `LLM_RETRY_BACKOFF_SECONDS`, `LLM_MAX_TOKENS` | Backend-only model provider configuration | Generated answers |
| `EMBEDDING_PROVIDER`, `EMBEDDING_MODEL_NAME`, `EMBEDDING_MODEL_REVISION`, `EMBEDDING_DIMENSION`, `EMBEDDING_DEVICE`, `EMBEDDING_BATCH_SIZE` | Embedding identity and processing parameters | Corpus ingestion and retrieval; dimension is fixed at 384 |
| `RETRIEVAL_DEFAULT_TOP_K`, `RETRIEVAL_MAX_TOP_K`, `WORKFLOW_MIN_RELEVANCE`, `WORKFLOW_DB_STATEMENT_TIMEOUT_MS` | Search bounds and workflow threshold | Retrieval |
| `GMAIL_REPORTING_ENABLED`, `GMAIL_REDIRECT_URI`, `GMAIL_TOKEN_ENCRYPTION_KEY`, `GMAIL_TIMEOUT_SECONDS`, `GMAIL_MAX_REPORTS_PER_HOUR` | Optional encrypted OAuth grant and email report controls | Gmail reporting only; default off |
| `SQLITE_FALLBACK_URL` | Path/URL for local SQLite | Offline development |

The frontend has no database connection and contains no provider secret. Its API URL is the public API address (`http://127.0.0.1:8000/api` by default), not a credential. Never put private values in `frontend/` or `window.API_BASE_URL`. The offline fallback deliberately contains synthetic patient records only; it does not contain prewritten research answers or evidence chunks.

## Migrations and data

Alembic is the canonical PostgreSQL schema history in `backend/alembic/versions/`. `alembic upgrade head` creates the patient/session/audit tables and enables the pgvector extension. Synthetic patient/paper records are seeded by backend startup. PDFs are not migrated: run the explicit ingestion command to extract page passages, embed them, and store model/version/hash provenance. The ingestion operation preserves the previous corpus if a replacement fails.

## Health and troubleshooting

`/api/health` reports database connectivity/backend, whether a non-empty embedded corpus exists, and boolean configuration flags only; it never returns credentials. `docker compose ps` and `docker compose logs api` show migration/startup diagnostics. Health may say database healthy but `retrieval_corpus_ready=false` until ingestion. SQLite health is suitable for patient list/demo browsing only. If a Google or model configuration flag is false, inspect the server-side `.env` key names and restart; don't paste secrets into browser tools or bug reports.

## Automated checks

From the repository root: `python -m unittest discover -s backend/tests -v`. These tests use fake model/retrieval adapters for deterministic behavior and do not prove live Google, model-provider, Docker image build, or PostgreSQL integration. For live retrieval, ingest into PostgreSQL and run `python -m backend.retrieval_cli query "..."`; for generated answers, complete the classroom script. Report observed provider/database results separately from unit-test results.
