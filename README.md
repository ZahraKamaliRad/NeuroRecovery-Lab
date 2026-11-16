# MindEvidence Lab

MindEvidence Lab is an educational research assistant for psychology students. It combines a vanilla HTML/CSS/JavaScript frontend, a Python API, PostgreSQL with pgvector, document ingestion, semantic retrieval, and an LLM answer workflow. Patient profiles are synthetic. This project is not clinically validated and must not be used for diagnosis or treatment decisions.

## Run locally with Docker

### Prerequisites

- Docker Desktop with Docker Compose v2
- Internet access for the first image build, Python packages, and embedding model download

### 1. Clone the repository and configure the environment

```sh
git clone https://github.com/ZahraKamaliRad/MindEvidence-Lab.git
cd MindEvidence-Lab
```

Create a local environment file from the example. Use the command for your shell:

```powershell
Copy-Item .env.example .env
```

```sh
cp .env.example .env
```

Edit `.env` and set a unique `POSTGRES_PASSWORD` and `SESSION_SECRET_KEY`. Add your own `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` for Google sign-in, and `AVALAI_API_KEY` for generated answers. These credentials are optional for starting the UI and API, but their corresponding features will be unavailable until configured. Keep real secrets in `.env`; never commit or share that file.

For Google OAuth, configure this exact authorized redirect URI in your Google OAuth client:

```text
http://127.0.0.1:8000/api/auth/callback
```

### 2. Add the research corpus

Place the three source PDFs in `data/papers/` (see [data/papers/README.md](data/papers/README.md)). The PDFs are intentionally not tracked by Git. Obtain them from an authorized source and check their terms before use. The API image build expects this directory to exist.

### 3. Build and start the application

```sh
docker compose up --build -d
docker compose ps
```

Wait until the `postgres` and `api` services show `healthy`, and `frontend` shows `healthy` (it may briefly show `health: starting`). Open:

- App: [http://127.0.0.1:3000](http://127.0.0.1:3000)
- API health: [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health)
- API documentation: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

Compose applies database migrations before starting the API. To see startup diagnostics:

```sh
docker compose logs -f api
```

### 4. Ingest documents and create embeddings

In a second terminal window, from the repository directory, run:

```sh
docker compose exec api python -m backend.retrieval_cli embed
```

Wait for `Ingestion status: completed`. The health response should then report `retrieval_corpus_ready: true`. The initial run downloads the embedding model and can take a few minutes. A Hugging Face unauthenticated warning is expected; a token is optional.

### Stop or reset

```sh
docker compose down
```

This preserves the PostgreSQL volume. To delete the local database and its ingested data as well, use `docker compose down -v`.

## Features and documents

- [Local setup and environment variables](docs/LOCAL_SETUP.md)
- [Architecture diagram](docs/ARCHITECTURE.md)
- [Classroom demonstration guide](docs/CLASSROOM_GUIDE.md)
- [Mode evaluation report](reports/mode-evaluation.md)

To run automated backend tests from a Python environment with project dependencies installed:

```sh
python -m unittest discover -s backend/tests -v
```

These automated tests do not by themselves verify live Google OAuth, provider access, Docker builds, or clinical accuracy. See the setup and evaluation documents for test scope and known limitations.

## Security and educational scope

The browser frontend must not contain database credentials, model-provider keys, Google client secrets, or private access tokens. Configure secrets only in the backend environment. Audit and retrieval traces are educational observability features and are not a clinical record system. See [docs/LOCAL_SETUP.md](docs/LOCAL_SETUP.md) before changing configuration.
