# NeuroRecovery Lab — Semantic Retrieval Setup

This feature embeds the PDFs in `data/papers/` and retrieves their exact extracted passages with PostgreSQL and pgvector. Retrieval is independent of an LLM; the API and UI return source passages before any answer-generation step.

## Requirements

- PostgreSQL 16 or newer with the `vector` extension installed.
- Python 3.11 or 3.12 recommended for the CPU PyTorch/Sentence Transformers stack.
- A database role that can create the project schema objects and enable `vector` (or an administrator who enables the extension first).
- Network access the first time the Hugging Face embedding model is downloaded.

The PostgreSQL server-side pgvector files must match the installed PostgreSQL major version. Installing the Python `pgvector` package alone does not install the server extension. On Windows, check whether PostgreSQL can see it with:

```powershell
& 'C:\Program Files\PostgreSQL\16\bin\psql.exe' -h localhost -U postgres -d postgres -c "SELECT name, default_version, installed_version FROM pg_available_extensions WHERE name = 'vector';"
```

If that query returns no rows, install a pgvector server build for PostgreSQL 16 before running the migration. The official [pgvector Windows instructions](https://github.com/pgvector/pgvector#installation) use Visual Studio C++ support and `nmake`. For PostgreSQL 16, run these commands from **x64 Native Tools Command Prompt for Visual Studio as Administrator**:

```cmd
set "PGROOT=C:\Program Files\PostgreSQL\16"
cd %TEMP%
git clone --branch v0.8.7 https://github.com/pgvector/pgvector.git
cd pgvector
nmake /F Makefile.win
nmake /F Makefile.win install
```

`psql.exe` can be invoked by its full path even when it is not on `PATH`.

The supplied corpus has three English PDFs: the WHO mhGAP guideline, the Cochrane alcohol use disorder review, and the NIDA treatment principles guide.

## Configure

Copy the repository-root `.env.example` to `.env` and set the PostgreSQL credentials. Keep the password identical in `POSTGRES_PASSWORD` and `DATABASE_URL` when `DATABASE_URL` is explicitly set. The default host is `localhost`, which works when PostgreSQL listens on the local IPv6 loopback as well as IPv4.

The default model is `sentence-transformers/all-MiniLM-L6-v2`, dimension 384. `EMBEDDING_MODEL_REVISION=main` is resolved to the immutable Hugging Face commit when the model loads; the resolved commit, dimension, provider, and Sentence Transformers package version are recorded in each ingestion run and chunk. For repeatable deployments, set the revision to a specific Hugging Face commit hash. Changing model, revision, dimension, provider, or embedding library version while chunks are present is rejected. To intentionally replace the vector space, run ingestion with `--rebuild` after choosing the new settings.

The Docker setup uses `data/embedding-cache/` as a persistent Hugging Face cache. Once the pinned model revision is fully present, setting `HF_HUB_OFFLINE=1` keeps ingestion and querying local. Restore `HF_HUB_OFFLINE=0` when a new model needs downloading.

## Install and migrate

```powershell
python -m pip install -r backend/requirements.txt
alembic -c backend/alembic.ini upgrade head
```

The Alembic revision creates the `vector` extension, the fixed `vector(384)` column, provenance tables, topic-filter tables, dimension constraints, and a database trigger that rejects chunks whose model metadata differs from the active embedding profile. The equivalent SQL migration is available to projects that use `python -m backend.database.manage_db migrate`.

## Embed the corpus

```powershell
python -m backend.retrieval_cli embed
```

The CLI extracts page text with `pdfplumber`, splits it into deterministic overlapping chunks, and processes embeddings in bounded batches. Transient batch failures are retried with exponential backoff. If a batch still fails or returns invalid vectors, the run is marked `failed` with source file, PDF page, chunk ID, and error details; the previous searchable corpus is left intact. A successful run replaces the indexed corpus transactionally.

The `section` field is taken from nearby PDF headings when detected. Page values are one-based physical PDF page numbers, which remain stable even when a printed page number differs because of front matter.

## Search without an LLM

```powershell
python -m backend.retrieval_cli query "What does the guideline say about opioid agonist maintenance?" --top-k 5 --topic opioids
```

The CLI prints the complete extracted passage, source PDF, document title, section, PDF page, chunk ID, cosine distance, similarity, and active model version. The API accepts the same query:

```http
POST /api/retrieval/search
Content-Type: application/json

{
  "query": "What does the guideline say about opioid agonist maintenance?",
  "top_k": 5,
  "topics": ["opioids"]
}
```

The response includes `chunk_text`, `document_title`, `section`, `page_start`, `page_end`, `chunk_id`, `source_file`, `topics`, `cosine_distance`, `similarity`, and the retrieval/model settings. Results are ordered by cosine distance ascending and then chunk ID for deterministic ties.

The current corpus contains only three PDFs and is small enough for an exact cosine scan. This avoids approximate-neighbor recall loss and avoids the training/build overhead of IVFFlat. B-tree indexes support topic and source filtering. Revisit this choice if the corpus grows enough for measured exact-scan latency to become a problem.

Cosine similarity and distance are ranking signals only. They are not probabilities of correctness, source quality, or clinical applicability.

## UI behavior

The chat sends each question to `POST /api/retrieval/search`. The Evidence Inspector displays the complete passages and source metadata returned by the API. This feature does not generate an answer, and no mock passage is substituted when PostgreSQL or the model is unavailable. Top-k and topic filters are selectable in the inspector.

## Evaluation

The ten labeled document-level queries are in `backend/evaluation/retrieval_queries.json`. Run:

```powershell
python -m backend.retrieval_evaluation --top-k 6
python -m backend.retrieval_evaluation --top-k 6 --output backend/evaluation/latest_report.json
```

The script reports macro document Recall@k and query hit rate, plus per-query retrieved source IDs. The gold labels are intended for a small smoke evaluation and should be reviewed by a domain expert before being used to compare model quality. Recall measures whether expected source documents appear; it does not establish that a retrieved passage is correct or appropriate.

## Offline and service errors

The existing SQLite fallback remains available for patient browsing, but semantic search and corpus ingestion require PostgreSQL with pgvector. The retrieval endpoint returns a structured `503` if SQLite is active, the corpus has not been embedded, or the embedding model cannot load; it returns `409` if the runtime embedding profile differs from the stored profile.
