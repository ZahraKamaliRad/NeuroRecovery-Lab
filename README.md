# MindEvidence Lab

MindEvidence Lab is an educational research assistant for psychology students. It combines a vanilla HTML/CSS/JavaScript frontend, a Python API, PostgreSQL with pgvector, document ingestion, semantic retrieval, and an LLM answer workflow. Patient profiles are synthetic. This project is not clinically validated and must not be used for diagnosis or treatment decisions.

## Run locally with Docker

### Prerequisites

- Docker Desktop with Docker Compose v2
- Git
- Internet access for the first image build, Python packages, and embedding model download

### 1. Configure environment

From the repository directory, create your private environment file:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and set a unique `POSTGRES_PASSWORD` and `SESSION_SECRET_KEY`. Add `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` for Google sign-in, and `AVALAI_API_KEY` for generated answers. Keep actual secrets in `.env`; never commit that file. The UI and API can start without Google or answer-provider credentials, but those features will be unavailable.

For Google OAuth, configure this exact authorized redirect URI in your Google OAuth client:

```text
http://127.0.0.1:8000/api/auth/callback
```

### 2. Add the research corpus

Place the three source PDFs in `data/papers/` (see [data/papers/README.md](data/papers/README.md)). The PDFs are intentionally not tracked by Git. Make sure you have the right to use the copies you provide. The API image build expects this directory to exist.

### 3. Build and start the application

```powershell
docker compose up --build -d
docker compose ps
```

Wait until the `postgres` and `api` services show `healthy`, and `frontend` shows `healthy` (it may briefly show `health: starting`). Open:

- App: [http://127.0.0.1:3000](http://127.0.0.1:3000)
- API health: [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health)
- API documentation: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

Compose applies database migrations before starting the API. To see startup diagnostics:

```powershell
docker compose logs -f api
```

### 4. Ingest documents and create embeddings

In a second PowerShell window, from the repository directory, run:

```powershell
docker compose exec api python -m backend.retrieval_cli embed
```

Wait for `Ingestion status: completed`. The health response should then report `retrieval_corpus_ready: true`. The initial run downloads the embedding model and can take a few minutes. A Hugging Face unauthenticated warning is expected; a token is optional.

### Stop or reset

```powershell
docker compose down
```

This preserves the PostgreSQL volume. To delete the local database and its ingested data as well, use `docker compose down -v`.

## Features and documents

- [Local setup and environment variables](docs/LOCAL_SETUP.md)
- [Architecture diagram](docs/ARCHITECTURE.md)
- [Classroom demonstration guide](docs/CLASSROOM_GUIDE.md)
- [Mode evaluation report](reports/mode-evaluation.md)

To run automated backend tests from a Python environment with project dependencies installed:

```powershell
python -m unittest discover -s backend/tests -v
```

These automated tests do not by themselves verify live Google OAuth, provider access, Docker builds, or clinical accuracy. See the setup and evaluation documents for test scope and known limitations.

## Security and educational scope

The browser frontend must not contain database credentials, model-provider keys, Google client secrets, or private access tokens. Configure secrets only in the backend environment. Audit and retrieval traces are educational observability features and are not a clinical record system. See [docs/LOCAL_SETUP.md](docs/LOCAL_SETUP.md) before changing configuration.
