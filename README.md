<div align="center">
  <img src="frontend/favicon.svg" alt="NeuroRecovery Lab logo" width="72" height="72">
  <h1>NeuroRecovery Lab</h1>
  <p><strong>A traceable research assistant for addiction psychology education</strong></p>
  <p>Retrieval-Augmented Generation · LangGraph · PostgreSQL/pgvector · Synthetic teaching cases</p>
</div>

NeuroRecovery Lab lets psychology students explore an English research corpus, compare model knowledge with retrieved evidence, and examine ten fictional adult case dossiers. The workflow records retrieval decisions, displays source passages, and checks citation identifiers before showing a structured answer.

This educational research prototype is not clinically validated. Use synthetic cases and educational questions only. Never enter identifiable patient information or use the answers for individual treatment decisions.

## Contents

- [Features and preview](#features-and-preview)
- [Run locally](#run-locally-with-docker)
- [Try the three modes](#try-the-three-modes)
- [Architecture](#architecture)
- [Tests and evaluation](#tests-and-evaluation)
- [Troubleshooting](#troubleshooting)
- [Privacy, sources and license](#privacy-sources-and-license)

## Features and preview

![NeuroRecovery Lab desktop research workspace](docs/screenshots/workspace.png)

<details>
<summary>Explore a synthetic case dossier</summary>

![Synthetic teaching-case dossier in NeuroRecovery Lab](docs/screenshots/case-dossier.png)

</details>

- **Patient Explorer** — ten fictional teaching cases with search, filters, diagnoses, histories and case dossiers.
- **Research consultation** — General Knowledge, RAG and Both answer modes, optional synthetic case context and streaming workflow progress.
- **Evidence Inspector** — exact extracted passages, configurable top-k and topic filter, similarity scores, PDF page/section and clickable citation details.
- **Execution trace** — seven auditable workflow steps, including evidence assessment and citation validation.
- **Activity Timeline and optional Google sign-in** — local teaching sessions and audit history. Optional Gmail activity reporting can be configured explicitly.
- **Local-first setup** — Docker Compose launches the frontend, API and persistent database on loopback. Embeddings are calculated on the local CPU. Generated answers use the configured remote model provider.

## Run locally with Docker

### 1. Prerequisites

- [Git](https://git-scm.com/downloads)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) for Windows/macOS, or Docker Engine with Compose v2 on Linux.
- Internet access for the first image build, the initial embedding model download and remote model generation.
- A GapGPT API key (or another supported OpenAI-compatible provider) if you want to generate answers. Access to the selected model is required for all three answer modes. Pure retrieval, browsing and API documentation can work without a model key.
- Local disk space for the Docker images and model. The first build may take several minutes or longer, depending on your connection and CPU.

Start Docker Desktop (or the Docker Engine) and confirm `docker compose version` works.

### 2. Clone and configure

On GitHub, choose **Code → HTTPS** and copy the repository's URL. Replace `REPOSITORY_CLONE_URL` below with that URL.

```bash
git clone REPOSITORY_CLONE_URL NeuroRecovery-Lab
cd NeuroRecovery-Lab
```

Copy the example configuration to `.env`.

Windows PowerShell

```powershell
Copy-Item .env.example .env
```

macOS/Linux

```bash
cp .env.example .env
```

Open `.env` in a text editor. Replace the sample database password and session secret with your own random values. Set the following provider values with your own GapGPT credentials and a model available on your account.

If Python is installed, generate a random session secret by running `python -c "import secrets; print(secrets.token_urlsafe(32))"` locally. Set the output as `SESSION_SECRET_KEY` in `.env`. You can use a second generated value for `POSTGRES_PASSWORD`.

```dotenv
GAPGPT_API_KEY=put_your_own_key_here
GAPGPT_ENDPOINT=https://api.gapgpt.ir/v1
MODEL_NAME=gpt-4o-mini
GAPGPT_API_STYLE=responses
GAPGPT_REASONING_EFFORT=none
GAPGPT_TIMEOUT_SECONDS=90
GAPGPT_MAX_RETRIES=3
GAPGPT_RETRY_BACKOFF_SECONDS=5.0
HF_HUB_OFFLINE=0
```

`gpt-4o-mini` was used in the live comparison report. You may set another model supported by your provider, such as `gapgpt/deepseek-v4.1-flash` where available. `GAPGPT_API_KEY` belongs in the backend `.env` file. Never commit or share the file.

Google sign-in is optional. Leave `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` empty for the basic demo. To enable it, follow [Google OAuth setup](docs/GOOGLE_OAUTH_SETUP.md) and register the redirect URI `http://127.0.0.1:8000/api/auth/callback`. Optional Gmail reporting is disabled by default and has its own explicit setup in that guide.

See [Local setup](docs/LOCAL_SETUP.md) for all settings and [Provider integration](docs/DEEPSEEK_INTEGRATION.md) for the alternative Chat Completions configuration.

### 3. Obtain the research sources

For the full RAG demo, download the following PDFs using the linked official or authorized sources. Save them with the exact filenames in `data/papers/`.

| Document | Filename | Source |
| --- | --- | --- |
| WHO mhGAP guideline, third edition (2023) | `9789240084278-eng.pdf` | [WHO publication](https://www.who.int/publications/i/item/9789240084278) |
| NIDA Principles of Drug Addiction Treatment, revised 2018 | `podat-3rdEd-508.pdf` | [NIDA PDF archive](https://archives.nida.nih.gov/sites/default/files/podat-3rdEd-508.pdf) |
| Cochrane review CD015673 (2025) | `CD015673.pdf` | [PubMed Central article](https://pmc.ncbi.nlm.nih.gov/articles/PMC11924338/) · [Publisher DOI](https://doi.org/10.1002/14651858.CD015673.pub2) |

Download the actual full-text PDFs from these sources or through your authorized institutional access. The files are excluded from Git. Read the [corpus guide and rights notes](data/papers/README.md) before downloading or sharing them. If you only want General Knowledge or to browse fictional cases, skip corpus download and ingestion. The evidence workflow will report that the research corpus is unavailable until indexed.

### 4. Build and launch

From the repository root

```bash
docker compose up --build -d
docker compose ps
```

Compose creates the database and applies Alembic migrations automatically. Wait for all three services to become healthy. The first image build may take time because it installs the Python dependencies and CPU PyTorch.

| Service | Local URL |
| --- | --- |
| Application | [http://127.0.0.1:3000](http://127.0.0.1:3000) |
| API docs (Swagger UI) | [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) |
| API health | [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health) |
| PostgreSQL | `127.0.0.1:5433` (from the example configuration) |

### 5. Index the source PDFs once

Once the API is healthy and the PDFs are present in the image, run

```bash
docker compose exec api python -m backend.retrieval_cli embed
```

This extracts text from the PDFs, creates chunks, downloads the pinned `all-MiniLM-L6-v2` embedding model on first use, and saves 384-dimensional vectors to pgvector. Wait for `Ingestion status: completed` and check that `retrieval_corpus_ready` is `true` in the API health response. The number of indexed passages may vary with the exact PDF editions.

To check retrieval independently of the remote LLM, run

```bash
docker compose exec api python -m backend.retrieval_cli query "What does research say about treatment retention in addiction treatment?"
```

The model cache is kept in `data/embedding-cache/`. After a successful model download, you can optionally set `HF_HUB_OFFLINE=1` to avoid checking the model registry again. Keep it at `0` for a fresh clone or a new model revision.

If you add or replace PDFs after the initial build, run `docker compose up --build -d api` and then rerun the ingestion command. See the [local setup guide](docs/LOCAL_SETUP.md) before rebuilding an embedding profile.

### 6. Start, stop and update later

```bash
# Start again using the existing database.
docker compose up -d

# View logs if a service fails.
docker compose logs -f api

# Stop services while preserving the database.
docker compose down
```

After pulling code changes, use `docker compose up --build -d`. A full local reset is possible with `docker compose down -v`, which deletes the PostgreSQL data volume, including saved sessions and the corpus index. Run it only if you intend to remove the local database.

## Try the three modes

1. Open the app and leave **Include selected synthetic teaching case** unchecked for a corpus-only comparison. Set **Top results** to `6` and **Topic filter** to `All topics`.
2. Select **General Knowledge** and ask `What does research say about treatment retention in addiction treatment?`
3. Repeat the same question in **RAG**, then **Both**.
4. Open a numbered source in the RAG answer and inspect its excerpt and PDF page. Expand **Claims and source links** and **Execution trace** to inspect the structured response.

| Mode | Uses indexed corpus | Expected output |
| --- | --- | --- |
| General Knowledge | No | Model-generated explanation labeled as unverified against the corpus, with no research citations |
| RAG | When the workflow requires research | Retrieved passages, research answer, corpus citations and coverage assessment |
| Both | When the workflow requires research | Separate research and general-knowledge sections with research citations where evidence is available |

For a case-based exercise, select a fictional case, open **View Case Dossier**, enable the synthetic-context checkbox and choose a suggested educational question. See [Classroom guide](docs/CLASSROOM_GUIDE.md) for more examples.

## Architecture

```mermaid
flowchart LR
    UI[HTML, CSS, JS] --> API[FastAPI]
    API --> G[LangGraph workflow]
    G --> Classify[Validate and classify question]
    Classify --> Decision{Research needed?}
    Decision -- Yes --> Embed[Local query embedding]
    Embed --> Search[(PostgreSQL + pgvector)]
    Search --> Assess[Assess passages]
    Assess --> LLM[GapGPT / model provider]
    Decision -- No --> LLM
    LLM --> Validate[Validate citation IDs]
    Validate --> UI
    Docs[Local PDFs] --> Ingest[Extract and chunk]
    Ingest --> Vectors[Local embedding model]
    Vectors --> Search
```

| Component | Technology |
| --- | --- |
| Frontend | HTML, CSS, JavaScript, DM Sans, nginx |
| API | Python 3.12, FastAPI, Pydantic |
| Orchestration | LangGraph with explicit workflow nodes and streaming progress |
| Embeddings | sentence-transformers/all-MiniLM-L6-v2, pinned revision, 384 dimensions |
| Persistence | PostgreSQL, pgvector, SQLAlchemy, Alembic |
| Answer generation | GapGPT Responses API and legacy OpenAI-compatible Chat Completions |
| Local environment | Docker Compose |

Read the [detailed architecture](docs/ARCHITECTURE.md), [workflow design](docs/LANGGRAPH_ORCHESTRATION.md) and [retrieval documentation](docs/SEMANTIC_RETRIEVAL.md).

## Tests and evaluation

The offline backend suite uses SQLite and controlled provider/retrieval adapters. It exercises API behavior, access boundaries, embeddings and chunking logic, workflow routing and citation validation without a paid model key or research PDFs. GitHub Actions runs this suite and checks frontend JavaScript syntax on pushes and pull requests.

To run it locally inside the already-built API image with an isolated SQLite database

```bash
docker compose exec -e POSTGRES_HOST=127.0.0.1 -e POSTGRES_PORT=1 -e ALLOW_SQLITE_FALLBACK=true -e SQLITE_FALLBACK_URL=sqlite:////tmp/neurorecovery-tests.db -e GAPGPT_API_KEY= -e GAPGPT_ENDPOINT= -e AVALAI_API_KEY= -e DEEPSEEK_API_KEY= api python -m unittest discover -s backend/tests -v
```

For an actual indexed PostgreSQL corpus, the integration test can also run inside the API container.

```bash
docker compose exec api python -m unittest discover -s backend/tests -p test_live_rag_integration.py -v
```

The [mode evaluation report](reports/mode-evaluation.md) records the dated live GapGPT verification, retrieved passage counts and citation-ID results. Similarity scores are rankings. Valid citation identifiers establish traceability, while clinical and factual answer quality require independent evaluation.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Docker command fails | Start Docker and run `docker compose version`. |
| Port already in use | `.env` defaults the local database port to 5433. Choose another unused database port if needed. The frontend and API require ports 3000 and 8000 for their default URLs. |
| API not healthy | Use `docker compose logs --tail 100 api` and `docker compose logs --tail 100 postgres`. Confirm passwords and configuration match the database volume. |
| `retrieval_corpus_ready: false` | Confirm the PDFs have the exact expected filenames, rebuild the API if they were added after the image build, and run `embed`. |
| Embedding model fails to load | Set `HF_HUB_OFFLINE=0` and check access to the Hugging Face model registry. The first download needs internet. |
| Provider returns 401/403 | Confirm your own key, endpoint, account permissions and model access. |
| Provider returns 429 or intermittent 5xx | Verify provider balance or quota and allow time for retries. The default timeout is 90 seconds per attempt, with up to 3 retries and exponential backoff. A slow request can take several minutes while the retrieved passages remain visible. |
| Google sign-in unavailable | Optional Google client values and exact redirect URI must be configured. Anonymous research consultation still works. |
| UI still shows an old version | Rebuild frontend with `docker compose up --build -d frontend` and hard-refresh your browser. |

## Privacy, sources and license

The default Compose ports bind to the local computer. Questions, relevant retrieved excerpts and any selected synthetic case context are sent to the configured remote answer provider for generation. Embedding and vector storage are local. Optional Google sign-in stores session and account data locally, and optional Gmail reporting uses its dedicated consent flow. Use fictional cases only and review the remote provider's terms before submitting text.

The original project code is provided under the [MIT License](LICENSE). The locally bundled DM Sans font is under its [SIL Open Font License](frontend/fonts/DM-Sans-OFL.txt). Research publications, extracted text and third-party assets retain their respective rights and are outside the project's code license. See [corpus rights and source links](data/papers/README.md).

For local development details, including SQLite fallback and Gmail configuration, see [Local setup](docs/LOCAL_SETUP.md). For the API contract see [API documentation](docs/API_DOCUMENTATION.md).
