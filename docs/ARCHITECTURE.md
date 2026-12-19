# Architecture

```mermaid
flowchart LR
  Browser[Vanilla HTML CSS JavaScript<br/>No private credentials] -->|HTTP /api, HttpOnly cookie| API[FastAPI API]
  API --> Auth[Google OAuth and session service]
  API --> Audit[Owner-scoped audit log]
  API --> Graph[LangGraph workflow]
  Graph --> Cases[(PostgreSQL synthetic cases)]
  Graph --> Retrieval[Embedding query and pgvector cosine search]
  Ingest[PDF ingestion CLI<br/>PDF text + chunking + embeddings] -->|chunks and vectors| Retrieval
  PDFs[WHO mhGAP, NIDA, Cochrane PDFs] --> Ingest
  Retrieval --> Graph
  Graph --> DeepSeek[DeepSeek via GapGPT or AvalAI<br/>server-to-server]
  Graph --> API
  API --> Browser
  Audit --> Cases
  OAuth[Google OAuth] --> Auth
  Gmail[Optional Gmail send scope<br/>separate opt-in] -. authorized only .-> Audit
```

The workflow classifies intent and mode, optionally loads a synthetic patient dossier, decides whether corpus retrieval is allowed, retrieves threshold-qualified passages, generates structured JSON, validates model citation IDs against actual retrieved/patient fact IDs, then returns an execution trace and writes allow-listed audit events. General Knowledge mode branches around corpus search; RAG and Both can retrieve. Similarity is ranking, not probability or clinical relevance.
