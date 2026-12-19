# Classroom demonstration guide (about 8 minutes)

## Before class

- Start Compose, run migrations via normal startup, and ingest the included source PDFs. Confirm `/api/health` says PostgreSQL connected and corpus ready.
- Configure Google OAuth with the documented callback and the GapGPT API key (or another configured provider) if the class will use live sign-in/model generation. A moderator can demonstrate a fake-data login only in an explicitly isolated local test setup; do not present it as Google authentication.
- Use only one of the ten synthetic patient cases. Confirm the UI labels cases synthetic. Optional Gmail stays disabled unless specifically configured and the signed-in user grants its send permission.

## Script

1. At `http://127.0.0.1:3000`, select **Sign in with Google**. Show the redirect and signed-in identity. Explain that the API stores an opaque HttpOnly session cookie and Google credentials stay server-side.
2. Select synthetic case **P-001** and point out the fictional-record label. Explain that selecting a case does not turn research into individualized clinical advice.
3. Ask: **“What does the Cochrane review report about psychosocial interventions for alcohol use disorder?”** Use RAG mode. Open the retrieval trace; select a result to show its paper title/page and highlighted PDF source passage. Explain that citation IDs are accepted only when they came from returned chunks.
4. Repeat the same question with **General Knowledge** mode. Show the trace's skipped retrieval and the absence of retrieved chunk citations. Explain that the result is not corpus-verified.
5. Ask: **“What does the corpus say about the 2026 neurofeedback trial for gaming disorder?”** Use RAG. Show the no-evidence state and explain the relevance threshold. Do not encourage the model to fill the gap.
6. Open the audit timeline for the session. Show event types, timestamps, correlation ID, model/retrieval status and that free-form prompts/tokens are not logged in the allow-listed event metadata.
7. Optional: inspect Gmail status. Only if enabled and the user knowingly completed the Gmail consent flow, send the minimal activity report. Otherwise show the disabled/off state.

## What each component demonstrates

| Component | Teaching point |
|---|---|
| Vanilla browser UI | Public client calls an API; it never gets database/model/OAuth secrets |
| Google OAuth + HttpOnly session | Identity and backend session handling; authorization is checked server-side |
| Synthetic case tables | Patient access is constrained to fictional teaching records |
| PDF ingestion + sentence-transformers | Documents become page-linked chunks and 384-dimensional vectors |
| pgvector | Similarity search ranks candidate evidence; scores are not truth probabilities |
| LangGraph | Explicit classification, retrieval, answer, citation validation, and trace states |
| DeepSeek / GapGPT or AvalAI | Structured generation is an external, fallible provider call |
| Citation validation | Model-supplied source IDs are filtered against returned evidence |
| Audit log | Reconstructs workflow actions without storing question text or prompts |
| Optional Gmail | Separate least-scope consent, encrypted token storage, and explicit send action |

## Known limitations

This is a classroom prototype, not production software or clinically validated decision support. The included documents are a small corpus; OCR and PDF heading extraction can be imperfect; embedding results depend on model version and threshold. The default `main` embedding revision is not immutable unless pinned before ingestion; changing model profile needs corpus rebuild. Similarity cannot establish applicability or evidence certainty. Provider answers may be wrong and are not independently graded. PostgreSQL retrieval is exact cosine scanning for this small corpus, not a tuned approximate index. Google/AvalAI/Gmail live flows require external setup; Gmail is intentionally off by default. The checked-in local SQLite file, if present, is not used as a portable database seed and has no embedded research corpus.

The old browser mock module contained static passages and answer text presented as authorized citations; those were removed because they did not come from the bundled source PDFs. A fresh database seed now catalogs the actual Cochrane PDF identifier `CD015673.pub2`. A pre-existing database is not silently rewritten by the seed loader; rebuild from an empty classroom database to get the corrected catalog metadata.
