# NeuroRecovery Lab

An educational AI research assistant for addiction psychology. NeuroRecovery Lab combines retrieval-augmented generation, ten synthetic teaching cases, traceable evidence and citation validation.

## Architecture

![NeuroRecovery Lab system architecture showing PDF ingestion, local vector retrieval, LangGraph orchestration and a configurable model provider](docs/architecture.svg)

The application runs locally with Docker Compose. FastAPI coordinates LangGraph, PostgreSQL/pgvector stores case data and research embeddings, and a configurable OpenAI-compatible provider generates structured answers through the backend.

## Features

- Ten synthetic patient dossiers with search, filters and optional case context.
- Semantic PDF search with passage excerpts, page references and relevance scores.
- Three answer modes and a traceable workflow with citation validation.
- Activity timelines, optional Google sign-in and optional Gmail reporting.

| Mode | Answer source |
| --- | --- |
| General Knowledge | Model knowledge |
| RAG | Relevant passages from the indexed research corpus |
| Both | Research evidence and general knowledge in separate sections |

## Quick start

**Prerequisites:** Git, Docker with Compose v2, internet access for the first build/model download, and your own API credentials for model generation.

### 1. Clone the repository

Copy the HTTPS URL from GitHub's **Code** button and replace `REPOSITORY_CLONE_URL`.

```bash
git clone REPOSITORY_CLONE_URL NeuroRecovery-Lab
cd NeuroRecovery-Lab
```

### 2. Configure the environment

Copy `.env.example` to `.env` using PowerShell or a Unix-compatible shell.

```powershell
Copy-Item .env.example .env
```

```bash
cp .env.example .env
```

Set your own `POSTGRES_PASSWORD` and `SESSION_SECRET_KEY`. Fill in the following values for your preferred OpenAI-compatible provider. Choose a model that supports JSON-object responses.

```dotenv
LLM_API_KEY=
LLM_BASE_URL=
LLM_MODEL=
LLM_API_STYLE=chat_completions
```

Use the API key, base URL and exact model ID supplied by your provider. Choose `chat_completions` or `responses` according to its API documentation. Keep `.env` private.

### 3. Add research PDFs

For RAG or Both mode, obtain the three source documents using the [corpus guide](data/papers/README.md) and save them in `data/papers/` with the specified filenames. The PDFs are excluded from Git. General Knowledge mode and case browsing can run without the research corpus.

### 4. Start and index

```bash
docker compose up --build -d
docker compose ps
```

Once the services are healthy, index the PDFs if you added them.

```bash
docker compose exec api python -m backend.retrieval_cli embed
```

The first build and embedding model download can take several minutes.

- **Application:** [http://127.0.0.1:3000](http://127.0.0.1:3000)
- **API documentation:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **API health:** [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health)

Stop the services with `docker compose down`. The database volume is preserved.

## Try it

Select each answer mode and ask the same question, such as *What does research say about treatment retention in addiction treatment?* Compare the answers and inspect the numbered research citations and execution trace. Enable synthetic case context for a case-based exercise.

## Documentation and evaluation

- [Local configuration and troubleshooting](docs/LOCAL_SETUP.md)
- [Model provider configuration](docs/MODEL_PROVIDER.md)
- [Research corpus and sources](data/papers/README.md)
- [Architecture and workflow](docs/ARCHITECTURE.md)
- [Classroom guide](docs/CLASSROOM_GUIDE.md)
- [Optional Google authentication](docs/GOOGLE_OAUTH_SETUP.md)
- [Mode evaluation and test results](reports/mode-evaluation.md)

GitHub Actions runs offline backend tests and checks frontend JavaScript and Compose configuration.

## License and educational scope

The project code uses the [MIT License](LICENSE). Research publications, models and third-party assets retain their own licenses. Model generation sends the question, selected teaching context and relevant excerpts to the configured endpoint.

All case profiles are fictional. This project is intended for educational research only and has no clinical validation. Do not enter real patient information or use generated answers for individual treatment decisions.
