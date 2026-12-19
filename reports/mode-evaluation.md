# Mode comparison report

## Publication readiness checks — 2026-12-19

The offline suite ran from a clean snapshot of the publishable files, without `.env`, the source PDFs or a cached embedding model. It completed 77 tests (76 passed and the live PostgreSQL test skipped). The separate live PostgreSQL/pgvector integration test then passed against the indexed local corpus using a deterministic model adapter, confirming that retrieved passages, citation IDs and PDF source references still flow through the workflow.

The redesigned frontend was built and run in Docker. Browser checks confirmed ten API-backed synthetic cases, the first-run guide, all three mode selectors, the dossier and timeline, collapsible claims/execution trace using a controlled response fixture, and a 390-pixel mobile layout without horizontal overflow. The README screenshots show the running local workspace and a fictional case dossier.

The three-mode live GapGPT comparison below remains the verified remote-generation result. During the release check, a new Both-mode request did not complete within the browser's 220-second observation window. The full API image rebuild was also interrupted while downloading the CPU PyTorch wheel, so the existing previously built API image was used with the updated Compose settings. All Docker services became healthy. CI is configured for push and pull-request validation but has not yet been executed by GitHub.

## Live verification — 2026-12-18

All three modes completed successfully through `POST /api/orchestration/stream` in the running Docker application, using GapGPT Responses API with `gpt-4o-mini`, PostgreSQL/pgvector, and the pinned all-MiniLM-L6-v2 384-dimensional embedding model. The same research question was sent with `top_k=6` in each mode.

> What does research say about treatment retention in addiction treatment?

| Mode | Result | Retrieved passages | Distinct research citation IDs | General answer | Research answer |
|---|---|---:|---:|---|---|
| General Knowledge | Complete | 0 | 0 | Yes | No |
| RAG | Complete | 6 | 3 | No | Yes |
| Both | Complete | 6 | 4 | Yes | Yes |

All cited research IDs matched the returned passages. General-knowledge claims had no citations. Retrieved evidence came from the NIDA research-based treatment guide, with similarity values from 0.680 to 0.734. The cited PDF source endpoint returned a valid PDF. The workflow reported no errors in any mode.

The Docker model cache now persists in `data/embedding-cache/`. The 90,868,376-byte model weight file matched the publisher's SHA-256 digest `53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db`; the existing pgvector index remained compatible. The Both-mode routing and prompts now explicitly return a separate general answer, including when no passage meets the relevance threshold. RAG excludes general-knowledge claims from its answer.

The offline automated suite completed 77 tests (76 passed and the PostgreSQL-only integration test skipped). Live SSE verification above exercised actual retrieval and generation, including source links. These observations establish workflow behavior and citation-ID agreement for this question. Answer factual or clinical quality requires separate evaluation.

## Previous baseline

At the earlier inspection the active local database was SQLite with 0 embedded research chunks. The original automated comparison below used controlled retrieval and model adapters. A larger live comparison using nine mode/question pairs can be run with `python -m backend.mode_evaluation --output reports/mode-evaluation-latest.json`.

## Automated behavior evidence

The unit suite exercises controlled retrieval/model adapters, not the live corpus or provider. It verifies:

| Mode / case | Automated result | Scope |
|---|---|---|
| RAG, relevant passage present | Workflow returns exact retrieved chunk text and source reference; valid citations survive validation and forged IDs are removed | Mocked chunk/model; not a real pgvector test |
| General Knowledge, research-shaped question | Retrieval function is not called; no corpus chunks/citations are returned | Mocked model; confirms mode branch |
| RAG, no relevant evidence | No retrieved passage meets threshold; generation is skipped and the no-evidence response is returned | Mocked low-similarity results |
| Both, case/research comparison | Patient facts and retrieved research are represented as distinct source types | Mocked case/retrieval/model |
| Audit event | Event persists with allow-listed metadata; query text, prompt, and token fields are dropped | Local database test; no live Google activity |

The earlier automated run completed **72 tests, 1 skipped**. The skip was the live PostgreSQL/pgvector source-reference test because that run used SQLite with no indexed corpus. Alembic successfully generated the full PostgreSQL migration SQL in offline mode, and `docker compose config -q` passed. Docker image builds and container startup were unavailable at that earlier inspection.

These results compare control flow, source separation, and citation handling. They do not compare factual answer quality, safety, or clinical outcomes. A live report records per-mode retrieval counts, chunk counts, completion, and citation-ID validity; it still does not grade truth. Manual classroom observations belong in a separate dated note.

## Predefined questions used by the live comparison

All three questions select the same fictional patient, P-001, so the mode comparison exercises both synthetic-case access and corpus access where the selected mode permits it.

1. For synthetic patient P-001, what does the Cochrane review report about psychosocial interventions for alcohol use disorder?
2. For synthetic patient P-001, how does research about treatment retention and ongoing care relate to the case?
3. For synthetic patient P-001, what does the corpus say about the 2026 neurofeedback trial for gaming disorder?

The last question is an intentional out-of-corpus probe. Inspect its passage text and source PDF; an empty or unsupported result is preferable to invented evidence.
