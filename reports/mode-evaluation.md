# Mode comparison report

**Status: live corpus/model comparison not run in this workspace.** At inspection time the active local database was SQLite with 0 embedded research chunks. No genuine pgvector retrieval or live mode-quality evaluation can be reported from it. Use `python -m backend.mode_evaluation --output reports/mode-evaluation-latest.json` after Compose startup, PDF ingestion, and DeepSeek-compatible provider configuration. The script uses the same three questions in General Knowledge, RAG, and Both (nine model calls).

## Automated behavior evidence

The unit suite exercises controlled retrieval/model adapters, not the live corpus or provider. It verifies:

| Mode / case | Automated result | Scope |
|---|---|---|
| RAG, relevant passage present | Workflow returns exact retrieved chunk text and source reference; valid citations survive validation and forged IDs are removed | Mocked chunk/model; not a real pgvector test |
| General Knowledge, research-shaped question | Retrieval function is not called; no corpus chunks/citations are returned | Mocked model; confirms mode branch |
| RAG, no relevant evidence | No retrieved passage meets threshold; generation is skipped and the no-evidence response is returned | Mocked low-similarity results |
| Both, case/research comparison | Patient facts and retrieved research are represented as distinct source types | Mocked case/retrieval/model |
| Audit event | Event persists with allow-listed metadata; query text, prompt, and token fields are dropped | Local database test; no live Google activity |

The final automated run completed **72 tests, 1 skipped**. The skip is the live PostgreSQL/pgvector source-reference test because this workspace uses SQLite with no indexed corpus. Alembic successfully generated the full PostgreSQL migration SQL in offline mode, and `docker compose config -q` passed. The Docker engine was not available in this environment, so image builds and container startup were not executed.

These results compare control flow, source separation, and citation handling. They do not compare factual answer quality, safety, or clinical outcomes. A live report records per-mode retrieval counts, chunk counts, completion, and citation-ID validity; it still does not grade truth. Manual classroom observations belong in a separate dated note.

## Predefined questions used by the live comparison

All three questions select the same fictional patient, P-001, so the mode comparison exercises both synthetic-case access and corpus access where the selected mode permits it.

1. For synthetic patient P-001, what does the Cochrane review report about psychosocial interventions for alcohol use disorder?
2. For synthetic patient P-001, how does research about treatment retention and ongoing care relate to the case?
3. For synthetic patient P-001, what does the corpus say about the 2026 neurofeedback trial for gaming disorder?

The last question is an intentional out-of-corpus probe. Inspect its passage text and source PDF; an empty or unsupported result is preferable to invented evidence.
