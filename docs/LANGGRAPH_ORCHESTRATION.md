# LangGraph orchestration

NeuroRecovery Lab routes one educational question through a typed LangGraph workflow. The API accepts a selected synthetic case ID, answer mode, optional topic filters, and a bounded `top_k` value. The same graph backs the synchronous run endpoint and the SSE progress endpoint.

## Architecture

```mermaid
flowchart TD
    A([Request]) --> B[Validate question and synthetic patient]
    B -->|invalid patient or validation failure| E[Safe error response]
    B --> C[Classify intent]
    C -->|unsupported or unsafe| U[Safe unsupported response]
    C -->|supported| D[Decide retrieval and source mode]
    D -->|patient history only / General Knowledge| S[Record retrieval skipped]
    D -->|research needed| R[Search pgvector]
    B -. selected case .-> P[(Patient database)]
    R --> V[Assess relevance and coverage]
    S --> V
    V --> G[Generate structured answer through provider]
    G -->|model error or invalid output| E
    G --> H[Validate citation IDs]
    H --> O[Answer, evidence, source mode, trace]
    R -. exact passages and metadata .-> O
    P -. synthetic facts with PAT IDs .-> O
    O --> API[POST /api/orchestration/run]
    O --> SSE[POST /api/orchestration/stream]
    SSE --> UI[Evidence Inspector and answer trace]
    API --> UI
```

The graph nodes are `validate_question`, `classify_question`, `decide_retrieval`, `retrieve_research_chunks` (or `skip_retrieval`), `assess_evidence`, `generate_answer`, `validate_citations`, and terminal safe/error nodes. Conditional edges prevent unsupported requests from reaching retrieval or the language model.

## State and safety

- Pydantic v2 models in `backend/app/schemas/workflow.py` define requests, graph state, patient facts, retrieved chunks, answer claims, conflicts, trace events, and responses.
- Patient facts and published research passages occupy separate state fields and receive separate citation ID namespaces (`PAT-*` and `CIT-*`). Synthetic facts are labeled hypothetical.
- Retrieved document text is passed as quoted untrusted data. It cannot enable tools or change backend routing; the model provider has no tool interface.
- Citation validation intersects every model supplied ID with the exact allowed patient facts or retrieved chunks. Evidence based answer prose is rebuilt only from claims with accepted citations. Unsupported IDs are removed and reported.
- Trace reasons describe routing, tool use, evidence coverage, and validation outcomes. Prompts and private chain-of-thought are never included.
- The configured database statement timeout is bounded to 1–120 seconds (`WORKFLOW_DB_STATEMENT_TIMEOUT_MS`, default 15 seconds). Retrieval `top_k` is capped by `RETRIEVAL_MAX_TOP_K`. The graph allows one model generation node; the existing provider applies its configured timeout and bounded upstream retry policy. Embedding retries remain controlled by `EMBEDDING_MAX_RETRIES`.
- Similarity values are ranking signals, not probabilities of correctness or clinical applicability. This is educational software; it does not diagnose, prescribe, or select individualized treatment.

## API

`POST /api/orchestration/run` returns a structured `WorkflowResponse` after the graph completes. `POST /api/orchestration/stream` emits Server-Sent Events: progress records after each node, then a `complete` event containing the final response. Progress includes retrieval decisions, evidence currently selected, retrieval settings, and the concise execution trace.

Example request:

```json
{
  "query": "Compare this patient's recorded history with research on treatment retention",
  "patient_id": "P-001",
  "mode": "both",
  "top_k": 6,
  "topics": ["treatment retention"]
}
```

The browser streams the workflow endpoint. The retrieval progress event carries the exact selected chunks and settings; the UI updates the Evidence Inspector from that event, then shows the final response and trace when the graph completes. Citation buttons open either the retrieved document passage or its synthetic case fact. The execution trace is expandable under each answer.

## Setup and evaluation

Install the backend dependencies, including LangGraph, into the project's virtual environment:

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

Set database, embedding, and backend-only model credentials in the root `.env`; the browser never receives provider credentials. Apply database migrations and embed the corpus before requesting a research-grounded answer. For history-only or unsupported questions, corpus embedding is not needed.

Run focused offline tests without starting the API server or contacting the model provider:

```powershell
.\.venv\Scripts\python.exe -m unittest backend.tests.test_workflow_service backend.tests.test_workflow_api
```

The workflow tests cover retrieval, synthetic case lookups, case/research comparison, empty evidence, invalid patient IDs, malformed model output, unsupported citations, contradictory evidence, and the trace API/SSE format.
