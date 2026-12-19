# NeuroRecovery Lab — Backend API Documentation (Batch 03)

This document provides complete technical specifications, schemas, endpoints, example requests, and operational setup for the **NeuroRecovery Lab Backend REST API**.

---

## 1. System Architecture & Technology Stack

The NeuroRecovery Lab backend exposes a high-performance REST API built with:
- **Framework:** [FastAPI](https://fastapi.tiangolo.com/) (Python 3.10+) with async request lifecycle.
- **ORM & Database Layer:** [SQLAlchemy 2.x](https://www.sqlalchemy.org/) with typed mappings, eager relationship prefetching (`selectinload`), and connection pooling.
- **Driver:** `psycopg` (v3) binary for PostgreSQL, with automatic low-latency fallback to SQLite (`dev_offline.db`) for isolated environments.
- **Schema & Validation:** [Pydantic v2](https://docs.pydantic.dev/latest/) with strict input validation, regex path constraints, and automated OpenAPI 3.1 JSON generation.
- **Database Migrations:** [Alembic](https://alembic.sqlalchemy.org/) managing versioned schema migrations (`backend/alembic/`).
- **Interactive Documentation:** Automatic Swagger UI (`/docs`) and ReDoc (`/redoc`).

```
                    ┌─────────────────────────────────┐
                    │  Frontend (Vanilla ES Modules)  │
                    │      http://127.0.0.1:3000      │
                    └────────────────┬────────────────┘
                                     │ JSON / HTTP (CORS)
                                     ▼
                    ┌─────────────────────────────────┐
                    │      FastAPI Router Layer       │
                    │      http://127.0.0.1:8000      │
                    │   /health /patients /sessions   │
                    └────────────────┬────────────────┘
                                     │
                    ┌────────────────▼────────────────┐
                    │  Service Layer & Pydantic v2    │
                    │  (Validation, Business Logic)   │
                    └────────────────┬────────────────┘
                                     │
                    ┌────────────────▼────────────────┐
                    │   SQLAlchemy 2.x ORM Engine     │
                    └───────┬─────────────────┬───────┘
                            │                 │
                (Live Port) │                 │ (Fallback / Test)
                            ▼                 ▼
                 PostgreSQL (5432)     SQLite (dev_offline.db)
                 Schema: patient_data
```

---

## 2. Authentication & Multi-Tenant Security Model (Batch 04)

NeuroRecovery Lab uses **Google OAuth 2.0 / OpenID Connect** as its sole identity provider:
- **Backend-Managed Session:** Client receives a secure, HttpOnly, SameSite=Lax cookie (`neurorecovery_session`). Client JavaScript never touches client secrets or session keys.
- **Stable Subject Identifier (`sub`):** Accounts are anchored to Google's immutable `sub` claim, not email alone, guaranteeing consistent identity across email updates.
- **Session Ownership Isolation:** Consultation sessions and messages are strictly scoped to the authenticated user (`owner_user_id = current_user.id`). Other users receive `403 Forbidden` if attempting to inspect or append messages.
- **CSRF State Protection:** `/api/auth/login` sets an HMAC-signed state cookie verified during the OAuth callback.

---

## 3. Endpoints Specification

### 3.1 Google Authentication Endpoints

#### Initiate Login
- **Endpoint:** `GET /api/auth/login`
- **Summary:** Initiates Google OpenID Connect authorization code flow. Sets signed CSRF state cookie and redirects browser to Google consent screen.

#### OAuth Callback
- **Endpoint:** `GET /api/auth/callback`
- **Summary:** Validates CSRF state, exchanges authorization code for tokens, verifies ID token signature and issuer, upserts local user via stable Google `sub`, issues HttpOnly session cookie, and redirects to frontend.

#### Current User Session Profile
- **Endpoint:** `GET /api/auth/me`
- **Summary:** Inspects authenticated session cookie and returns user profile. Returns 401 if unauthenticated.

#### Sign Out
- **Endpoint:** `POST /api/auth/logout`
- **Summary:** Revokes server-side session from PostgreSQL and clears HttpOnly session cookie.

#### Development Login (Local Testing Only)
- **Endpoint:** `POST /api/auth/dev-login`
- **Summary:** In `APP_ENV=development`, allows creating an authenticated test session without live Google credentials. Disabled in production.

---

### 3.2 Health Check
- **Endpoint:** `GET /api/health`
- **Summary:** API service status, environment, version, and live database connectivity.
- **Responses:**
  - `200 OK`: Service operational.

**Example Response:**
```json
{
  "status": "ok",
  "database_connected": true,
  "version": "0.3.0",
  "app_env": "development"
}
```

---

### 3.2 List Synthetic Patients
- **Endpoint:** `GET /api/patients`
- **Summary:** Returns paginated synthetic patient summary cards (`P-001` through `P-010`) with optional full-text search and category filtering.
- **Query Parameters:**
  | Parameter | Type | Default | Description |
  |---|---|---|---|
  | `limit` | integer | `10` | Maximum items per page (1 to 100). |
  | `offset` | integer | `0` | Number of records to skip. |
  | `search` | string | `null` | Full-text query on Name, ID, Diagnosis, or Occupation. |
  | `category` | string | `null` | Addiction category filter (e.g., `Alcohol`, `Opioid`, `Stimulant`, `Cannabis`, `Gambling`). |

**Example Response:**
```json
{
  "items": [
    {
      "id": "P-001",
      "name": "Alex M.",
      "age": 38,
      "gender": "Male",
      "occupation": "Senior Accountant",
      "primary_diagnosis": "Severe Alcohol Use Disorder (F10.20) with Early Alcoholic Steatohepatitis",
      "overall_severity": "SEVERE",
      "readiness_stage": "CONTEMPLATION",
      "brief_history": "Alex M. is a 38-year-old Senior Accountant presenting with a 12-year history of progressive alcohol consumption...",
      "is_synthetic": true,
      "synthetic_disclaimer": "SYNTHETIC RECORD: Generated solely for clinical research training and education. Not a real patient."
    }
  ],
  "meta": {
    "total": 10,
    "limit": 10,
    "offset": 0,
    "has_more": false
  }
}
```

---

### 3.3 Get Patient Case Dossier
- **Endpoint:** `GET /api/patients/{patient_id}`
- **Summary:** Retrieves full relational clinical dossier for a synthetic patient case.
- **Path Parameters:**
  - `patient_id` (string, pattern: `^P-[0-9]{3}$`, e.g., `P-001`).
- **Responses:**
  - `200 OK`: Full nested case dossier including substances, triggers, previous interventions, and latest physical/behavioral exam.
  - `404 Not Found`: Patient ID does not exist (`PATIENT_NOT_FOUND`).
  - `422 Unprocessable Entity`: Invalid Patient ID format (`VALIDATION_ERROR`).

**Example Response:**
```json
{
  "id": "P-001",
  "name": "Alex M.",
  "age": 38,
  "gender": "Male",
  "occupation": "Senior Accountant",
  "primary_diagnosis": "Severe Alcohol Use Disorder (F10.20) with Early Alcoholic Steatohepatitis",
  "overall_severity": "SEVERE",
  "readiness_stage": "CONTEMPLATION",
  "brief_history": "Alex M. is a 38-year-old Senior Accountant...",
  "synthetic_background": "Alex grew up in a household where social alcohol consumption was normalized...",
  "social_context": "Married, father of two young children (ages 6 and 9)...",
  "living_situation": "Suburban single-family home with spouse and children.",
  "family_history": "Paternal grandfather had documented severe alcohol use disorder...",
  "legal_or_employment_risk": "Received first formal human resources warning following missed morning audit meetings.",
  "suggested_questions": [
    "What is the pharmacological justification for selecting acamprosate over oral naltrexone for Alex?",
    "How do Alex's elevated AST/ALT ratio and physical signs impact detox timeline?"
  ],
  "is_synthetic": true,
  "synthetic_disclaimer": "SYNTHETIC RECORD: Generated solely for clinical research training and education. Not a real patient.",
  "substances": [
    {
      "id": "69201946-f94d-44a6-ba9c-ea9c6a782bb2",
      "substance_or_behavior_type": "Alcohol (Bourbon / Vodka)",
      "is_primary": true,
      "pattern_of_use": "Binge drinking escalating to continuous daily maintenance use",
      "frequency": "Daily, primarily late afternoon through late night",
      "route_of_administration": "Oral",
      "typical_daily_dose_or_duration": "10-14 standard drink units daily",
      "age_of_onset": 22,
      "years_of_regular_use": 12.0,
      "physical_tolerance_reported": true,
      "withdrawal_symptoms_description": "Morning diaphoresis, hand tremors, autonomic arousal",
      "last_used_date": "2026-02-12"
    }
  ],
  "triggers": [
    {
      "id": "893c5d6e-9ab1-42cd-8e4f-7a1b3c5d9e01",
      "category": "Interpersonal",
      "trigger_description": "Marital conflict regarding concealed drinking in the home office",
      "impact_level": "SEVERE",
      "is_modifiable": true,
      "coping_strategy_attempted": "Isolation and working late into the night",
      "notes": "Triggers rapid escalation from 4 units to 12+ units"
    }
  ],
  "previous_interventions": [
    {
      "id": "761d4a82-3bf9-4591-9e73-b295c5f49e10",
      "intervention_type": "Outpatient Psychotherapy",
      "modality_or_medication": "Cognitive Behavioral Therapy (CBT)",
      "approx_start_date": "2024-03-01",
      "approx_end_date": "2024-05-15",
      "duration_weeks": 10.0,
      "completion_status": "DISCONTINUED",
      "reported_outcome": "Brief reduction in drinking followed by full relapse",
      "perceived_barriers_or_reasons_for_relapse": "High corporate tax deadlines and untreated physical cravings"
    }
  ],
  "latest_observation": {
    "id": "f7e6939c-8d97-442e-8f69-13b4c97fa905",
    "observation_date": "2026-02-14",
    "readiness_stage": "CONTEMPLATION",
    "observed_behavioral_signs": "Fine bilateral postural tremors in hands during finger-to-nose testing...",
    "mental_status_exam_summary": "Alert and oriented x4. Speech clear but hesitant. Mood anxious and depressed...",
    "physical_exam_findings": "Bilateral postural hand tremor; mild scleral icterus; palmar erythema...",
    "vital_signs": { "bp": "142/92", "hr_bpm": 104, "rr": 18, "temp_c": 37.1 },
    "biomarkers_or_lab_findings": { "ast_u_l": 118, "alt_u_l": 56, "ast_alt_ratio": 2.1, "bac_g_dl": 0.04 },
    "current_progress_notes": "Day 4 of outpatient withdrawal monitoring. CIWA-Ar score 14...",
    "immediate_goals": "Complete medically supervised withdrawal taper; evaluate acamprosate.",
    "pedagogical_discussion_points": "Case P-001 highlights distinction between acamprosate and oral naltrexone."
  }
}
```

---

### 3.4 Get Patient Chronological History
- **Endpoint:** `GET /api/patients/{patient_id}/history`
- **Summary:** Returns chronologically ordered milestone trajectory events for a patient case.
- **Path Parameters:**
  - `patient_id` (string, pattern: `^P-[0-9]{3}$`).
- **Responses:**
  - `200 OK`: Array of milestone events ordered by `event_date ASC`.

---

### 3.5 List Authorized Research Papers
- **Endpoint:** `GET /api/papers`
- **Summary:** Returns the authorized clinical research guidelines corpus (WHO mhGAP 2023, NIDA Principles, Cochrane 2025).

---

### 3.6 Consultation Sessions & Messages
- **Endpoints:**
  - `GET /api/sessions`: List recent student consultation sessions (paginated).
  - `POST /api/sessions`: Initialize a new session linked to a synthetic patient case.
  - `GET /api/sessions/{session_id}/messages`: Retrieve conversation history.
  - `POST /api/sessions/{session_id}/messages`: Append user query or assistant response.

---

## 4. Example cURL Requests

### Health Check:
```bash
curl -X GET "http://127.0.0.1:8000/api/health" -H "Accept: application/json"
```

### Search Synthetic Patients by Keyword:
```bash
curl -X GET "http://127.0.0.1:8000/api/patients?search=Accountant" -H "Accept: application/json"
```

### Filter by Addiction Category:
```bash
curl -X GET "http://127.0.0.1:8000/api/patients?category=Opioid" -H "Accept: application/json"
```

### Fetch Patient Case Dossier:
```bash
curl -X GET "http://127.0.0.1:8000/api/patients/P-001" -H "Accept: application/json"
```

### Test Error Response (Non-Existent Patient):
```bash
curl -X GET "http://127.0.0.1:8000/api/patients/P-999" -H "Accept: application/json"
```
**Expected 404 Response:**
```json
{
  "error": {
    "code": "PATIENT_NOT_FOUND",
    "message": "Patient with ID 'P-999' was not found in synthetic research database.",
    "details": null
  }
}
```

### Create Consultation Session:
```bash
curl -X POST "http://127.0.0.1:8000/api/sessions" \
     -H "Content-Type: application/json" \
     -d '{
       "patient_id": "P-001",
       "title": "Alcohol Pharmacotherapy Review",
       "mode": "rag"
     }'
```

---

## 5. Setup & Running Instructions

### 1. Install Dependencies
```bash
pip install -r backend/requirements.txt
```

### 2. Configure Environment
Copy `.env.example` to `.env`:
```ini
APP_ENV=development
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=neurorecovery_lab
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_password
```
*(Note: If PostgreSQL is not running locally, the backend automatically connects to the high-performance local SQLite database `backend/dev_offline.db` without crashing).*

### 3. Start Backend Server
```bash
python backend/run.py
```
- API Base: `http://127.0.0.1:8000`
- Interactive Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc Specification: `http://127.0.0.1:8000/redoc`

### 4. Run Automated Test Suites
Run both data model and API test suites:
```bash
python -m unittest discover -s backend/tests
```
All 20 tests pass in < 1.0 second.

### 5. Launch Frontend
```bash
python -m http.server 3000 --directory frontend
```
Open `http://127.0.0.1:3000` in your web browser.

## 6. Semantic Retrieval (Batch 06)

### `POST /api/retrieval/search`

Embeds an English research question with the same version-locked profile used for the indexed PDFs, then ranks stored chunks with PostgreSQL pgvector cosine distance. The endpoint returns source passages only; it does not call an LLM.

**Request body:**

```json
{
  "query": "What does the guideline say about opioid agonist maintenance?",
  "top_k": 5,
  "topics": ["opioids"]
}
```

- `query`: trimmed text, 3–2000 characters.
- `top_k`: 1–25, default configured by `RETRIEVAL_DEFAULT_TOP_K`.
- `topics`: optional list; results match any selected topic.

Each result contains `chunk_id`, `chunk_text`, `document_title`, `section`, `page_start`, `page_end`, `source_file`, `topics`, `cosine_distance`, and `similarity`. `retrieval_settings` reports the exact model name/revision, dimension, ordering, strategy, top-k and active filters. Ties are ordered by chunk ID.

Cosine similarity and distance are ranking signals, not probabilities of correctness or applicability. PostgreSQL/pgvector is required. The API returns structured `503` errors when the corpus is not embedded or PostgreSQL is unavailable, and `409` when the runtime model profile differs from the stored corpus profile.

See [docs/SEMANTIC_RETRIEVAL.md](SEMANTIC_RETRIEVAL.md) for migrations, ingestion, CLI usage and the ten-query Recall@k evaluation.
