# NeuroRecovery Lab — Frontend (Batch 01)

NeuroRecovery Lab is an educational, RAG-based research assistant designed for psychology students studying addiction treatment. The application enables students to explore 10 synthetic adult patient cases, ask clinical guideline questions, and inspect verified evidence chunks retrieved from authorized research documents (WHO mhGAP, NIDA Principles of Addiction Treatment, and Cochrane Reviews).

> **Important Notice:** This is an educational tool, not a clinical diagnostic system. All 10 patient cases are synthetic teaching constructs (`P-001` through `P-010`).

---

## Technical Stack & Architecture

- **Vanilla Web Technologies:** Strictly HTML5, CSS3, and JavaScript (ES Modules). No frontend frameworks (React, Vue, Angular), transpilers, or external bundle tools.
- **Separation of Concerns:**
  - `frontend/index.html`: Semantic, accessible structure with ARIA landmarks.
  - `frontend/css/variables.css`: Design tokens, clinical/academic color palette, typography, and spacing.
  - `frontend/css/layout.css`: 3-column responsive desktop layout, mobile navigation, drawers, and modal backdrops.
  - `frontend/css/components.css`: Patient cards, evidence cards, chat bubbles, citation badges, timeline stream, and state notices.
  - `frontend/js/mockData.js`: Isolated mock data layer with 10 detailed synthetic patient cases, authorized research chunks, and simulated responses.
  - `frontend/js/state.js`: Pub/Sub state container managing active patient, mode, conversation history, evidence, and audit logs.
  - `frontend/js/patientView.js`: Patient Explorer rendering, search/category filtering, and detailed case dossier view.
  - `frontend/js/chatView.js`: Active consultation chat stream, prompt chips, and tripartite distinction between facts, evidence, and interpretations.
  - `frontend/js/evidenceView.js`: Evidence Inspector with similarity scores, citations, no-evidence state, and verbatim chunk modal.
  - `frontend/js/timelineView.js`: Real-time activity timeline and correlation ID audit logging.
  - `frontend/js/app.js`: Application bootstrapper and keyboard shortcut handlers.

---

## Run Instructions

Because the application uses native JavaScript ES Modules (`import`/`export`), it should be served via a local web server (to satisfy browser CORS security on modules).

### Option 1: Python (Recommended)
Open a terminal in the project directory:
```bash
# Navigate to the frontend directory
cd "f:\AI_Agentic\04\NeuroRecovery Lab\frontend"

# Launch standard Python HTTP server on port 8000
python -m http.server 8000
```
Then open your web browser and navigate to:
```
http://localhost:8000
```

### Option 2: Node.js (npx serve or live-server)
```bash
cd "f:\AI_Agentic\04\NeuroRecovery Lab\frontend"
npx serve .
```

---

## Implemented Interactions & Checklist

### 1. Patient Explorer (10 Synthetic Cases)
- [x] **10 Distinct Clinical Profiles (`P-001` to `P-010`)**: Covers Alcohol Use Disorder, Opioid Use Disorder, Stimulant Use Disorder (Methamphetamine & Cocaine), Cannabis Use Disorder, Behavioral Addictions (Gambling & Internet Gaming), and Polysubstance/Sedatives.
- [x] **Prominent Synthetic Labeling**: Every card and header displays a `SYNTHETIC` badge to guarantee non-clinical educational framing.
- [x] **Search & Filter**: Real-time search by Patient ID, patient name, diagnosis, or history, plus dropdown filtering by addiction category.
- [x] **Selection Interaction**: Clicking any patient card (or pressing `Enter`/`Space`) immediately switches the active consultation context in the chat and loads that patient's case history.

### 2. Patient Detail Dossier
- [x] **Comprehensive View**: Accessible via the "View Case Dossier" button in the consultation header.
- [x] **Structured Clinical Sections**: Synthetic Background & Social Context, Observed Behaviors & Physical Exam, Substance Escalation History, Documented Triggers & Stressors, Previous Interventions & Relapse Patterns, and Current Readiness for Change (Prochaska & DiClemente stages).
- [x] **Patient Fact Markers**: Distinct `[PATIENT FACT]` tags visually separating synthetic patient background from research literature.

### 3. Consultation Chat Interface
- [x] **Context Awareness**: Header displays active patient badge (`P-001 - Alex M. (Synthetic)`).
- [x] **Suggested Question Chips**: Pre-configured, high-yield research prompts tailored to the selected patient's diagnosis. Clicking a chip populates the question input.
- [x] **Tripartite Visual Distinction**:
  - **Patient Facts**: Styled with warm amber context markers.
  - **Retrieved Research Evidence**: Forest teal cards with book/citation icons, section titles, and page numbers.
  - **Model-Generated Synthesis**: Clean typography with `[GROUNDED RAG SYNTHESIS]` badge and inline interactive citation pills (`[C1]`, `[C2]`).
- [x] **Accessible Form Input**: Multi-line textarea with auto-focus shortcut (`/`), submit on `Enter`, and newline on `Shift + Enter`.
- [x] **Clear Conversation**: Allows students to reset consultation history for the active patient.

### 4. Source Modes
- [x] **RAG (Corpus Grounded)**: DeepSeek answers grounded in retrieved chunks from WHO mhGAP, NIDA Principles, and Cochrane Reviews, complete with inline clickable citation pills.
- [x] **General Knowledge**: Answers rely on parametric model memory without corpus retrieval. Evidence Inspector displays an informative inactive state.
- [x] **Both (Dual View)**: Renders a synchronized comparison view with both RAG Grounded Synthesis and Parametric General Knowledge side-by-side.

### 5. Evidence Inspector & Citation Modal
- [x] **Retrieved Chunks Stream**: Displays document title, section, page range, cosine similarity percentage (e.g., 94% Relevance), and quotation snippets.
- [x] **Interactive Citation Deep-Linking**: Clicking `[C1]` or `[C2]` inside a chat message or clicking an evidence card opens the **Corpus Document Excerpt Modal**.
- [x] **Verbatim Excerpt Modal**: Full excerpt text, metadata strip, and a guardrail notice stating that document text is treated strictly as untrusted input data.
- [x] **Keyboard Accessibility**: Modal can be closed using `Escape` or the close button.

### 6. Activity Timeline (Audit Trail)
- [x] **Chronological Event Stream**: Real-time logging of `QUERY_RECEIVED`, `EMBEDDING_SEARCH` (pgvector cosine retrieval), `CHUNKS_RETRIEVED`, and `LLM_SYNTHESIS`.
- [x] **Distributed Correlation IDs**: Every request lifecycle tracks an audit correlation ID (e.g., `ID: req-9884a2`), preparing for PostgreSQL audit table integration in Batch 09.
- [x] **Event Clear Control**: Reset activity log on demand.

### 7. State Handlers
- [x] **Loading State**: Displays animated spinner and status ("Retrieving vector embeddings in WHO mhGAP & Cochrane Review...") while disabling input buttons.
- [x] **Empty State**: Friendly guide when no conversation has taken place for a selected patient.
- [x] **Error State**: Header toolbar includes a **"Simulate Error State"** toggle button. When active, queries simulate an API timeout / network failure with recovery actions.
- [x] **No-Evidence State**: Header toolbar includes a **"Simulate No-Evidence"** toggle button. When active, queries simulate zero matching chunks above vector threshold, triggering the guardrail that states no evidence exists rather than hallucinating.

### 8. Google Sign-In Placeholder
- [x] **Official Google OAuth Branding**: Non-functional button located in the header with a "Batch 04" badge.
- [x] **Explanatory Tooltip**: Clicking explains that authentication is scheduled for Batch 04 and indicates the current session operates in mock student researcher mode.

---

## Preparation for Backend Integration (Batch 02 & Batch 03)

The PostgreSQL data model and reproducible seed dataset have been designed and implemented in **Batch 02**:
- Dedicated isolated schema: `patient_data`.
- 6 normalized tables: `patients`, `patient_history_events`, `substance_or_behavior_use`, `triggers_and_risk_factors`, `previous_interventions`, `progress_observations`.
- 10 stable synthetic adult patient cases: `P-001` through `P-010`.
- 100% of records strictly flagged as synthetic (`is_synthetic = TRUE`).
- See [docs/DATA_DICTIONARY.md](../docs/DATA_DICTIONARY.md) for full schema documentation.
- See [docs/FRONTEND_INTEGRATION_PLAN.md](../docs/FRONTEND_INTEGRATION_PLAN.md) for the contract and endpoint design planned for Batch 03 (FastAPI backend).
