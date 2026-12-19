# NeuroRecovery Lab: Frontend Mock-Data Integration Plan (Batch 02 → Batch 03)

This document specifies the migration plan to transition the NeuroRecovery Lab frontend from static in-memory mock data (`frontend/js/mockData.js`) to dynamic API endpoints powered by the PostgreSQL `patient_data` relational schema.

> **Status:** The PostgreSQL data model and seed dataset are fully implemented and verified in Batch 02. The REST API endpoints will be built in **Batch 03 (FastAPI Backend)**. The frontend will not be modified to call live endpoints until Batch 03.

---

## 1. Current State: Batch 01 Mock Data Architecture

In Batch 01, patient profiles were defined in `frontend/js/mockData.js` as an export array `SYNTHETIC_PATIENTS`:
```javascript
export const SYNTHETIC_PATIENTS = [
  {
    id: "P-001",
    name: "Alex M.",
    age: 42,
    gender: "Male",
    occupation: "Senior Accountant",
    addictionCategory: "Alcohol Use Disorder",
    severity: "Severe",
    briefHistory: "12-year progressive history...",
    syntheticBackground: "Synthetic Case P-001...",
    observedBehaviors: "Fine postural tremors...",
    history: "Began social weekend drinking at age 21...",
    triggers: "Unstructured solitary evenings...",
    previousInterventions: "Underwent inpatient medical detox twice...",
    progress: "Currently in the Contemplation stage...",
    suggestedQuestions: [ ... ]
  },
  // ... P-002 through P-010
];
```

The frontend controller (`frontend/js/state.js` and `patientView.js`) currently reads this static array synchronously on initialization.

---

## 2. Field-by-Field Mapping: Mock Data to PostgreSQL Schema

The table below documents how each property in `SYNTHETIC_PATIENTS` maps to the normalized PostgreSQL tables in `patient_data` or the consolidated view `patient_data.patient_profile_v`.

| Mock Data Property (`mockData.js`) | PostgreSQL Target Table | PostgreSQL Column(s) | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `patient_data.patients` | `id` | Exact match (`P-001` to `P-010`). |
| `name` | `patient_data.patients` | `synthetic_name` | Synthetic initials (e.g. "Alex M."). |
| `age` | `patient_data.patients` | `age` | Integer (`SMALLINT`). |
| `gender` | `patient_data.patients` | `gender` | String ("Male", "Female", "Non-binary"). |
| `occupation` | `patient_data.patients` | `occupation` | String. |
| `addictionCategory` | `patient_data.patients` | `primary_diagnosis` | Diagnostic categorization. |
| `severity` | `patient_data.patients` | `overall_severity` | Enum: `MILD`, `MODERATE`, `SEVERE`, `CRITICAL`. |
| `briefHistory` | `patient_data.patients` | `brief_history_summary`| High-level summary sentence. |
| `syntheticBackground` | `patient_data.patients` | `synthetic_background` | Psychosocial and demographic narrative. |
| `socialContext` *(new)* | `patient_data.patients` | `social_context`, `living_situation` | Now explicitly broken out. |
| `observedBehaviors` | `patient_data.progress_observations` | `observed_behavioral_signs` | Normalized observation record. |
| `history` | `patient_data.patient_history_events` | Rows joined on `patient_id` | Fully normalized into discrete chronological milestones with dates, ages, severity, and event types. |
| `triggers` | `patient_data.triggers_and_risk_factors` | Rows joined on `patient_id` | Normalized with `category`, `impact_level`, `is_modifiable`, and `coping_strategy_attempted`. |
| `previousInterventions` | `patient_data.previous_interventions` | Rows joined on `patient_id` | Normalized with `intervention_type`, `modality_or_medication`, `duration_weeks`, `completion_status`, and `perceived_barriers_or_reasons_for_relapse`. |
| `progress` | `patient_data.progress_observations` | `current_progress_notes`, `readiness_stage` | Staged according to Prochaska & DiClemente Transtheoretical Model. |
| `suggestedQuestions` | `patient_data.patients` | `suggested_research_questions` | JSONB array of strings. |
| `isSynthetic` *(new)* | All tables | `is_synthetic`, `synthetic_disclaimer` | Explicit safety flags for clinical research education. |

---

## 3. Future API Endpoints (Batch 03 FastAPI Contract)

In Batch 03, the FastAPI backend will expose the following REST endpoints under `/api`:

### 1. `GET /api/patients`
- **Purpose:** Populates the left-hand Patient Explorer list with summary cards.
- **SQL Source:** `patient_data.patient_profile_v`
- **Response Shape (JSON):**
```json
[
  {
    "id": "P-001",
    "name": "Alex M.",
    "age": 42,
    "gender": "Male",
    "occupation": "Senior Accountant",
    "primaryDiagnosis": "Alcohol Use Disorder (Severe, with Physiological Dependence)",
    "overallSeverity": "SEVERE",
    "readinessStage": "CONTEMPLATION",
    "briefHistory": "12-year progressive history of heavy alcohol intake...",
    "primarySubstance": "ALCOHOL",
    "totalTriggers": 4,
    "totalInterventions": 4,
    "isSynthetic": true
  }
]
```

### 2. `GET /api/patients/{id}/dossier`
- **Purpose:** Populates the modal/drawer Case Dossier view with structured clinical tabs.
- **SQL Source:** Query joining `patients`, `substance_or_behavior_use`, `triggers_and_risk_factors`, `previous_interventions`, and latest `progress_observations`.
- **Response Shape (JSON):**
```json
{
  "header": {
    "id": "P-001",
    "name": "Alex M.",
    "age": 42,
    "gender": "Male",
    "occupation": "Senior Accountant",
    "primaryDiagnosis": "Alcohol Use Disorder",
    "severity": "SEVERE",
    "readinessStage": "CONTEMPLATION",
    "syntheticBackground": "Synthetic Case P-001...",
    "socialContext": "Lives alone in rented urban apartment...",
    "livingSituation": "Solitary urban apartment",
    "familyHistory": "Paternal grandfather had documented history...",
    "legalOrEmploymentRisk": "Formal HR workplace performance review...",
    "isSynthetic": true,
    "syntheticDisclaimer": "SYNTHETIC RECORD: Created exclusively for addiction-treatment research education."
  },
  "substances": [
    {
      "type": "ALCOHOL",
      "isPrimary": true,
      "patternOfUse": "Daily morning drinking...",
      "frequency": "DAILY",
      "route": "ORAL",
      "dailyDose": "14–18 standard units daily",
      "onsetAge": 21,
      "yearsUse": 12.0,
      "toleranceReported": true,
      "withdrawalSigns": "Severe coarse bilateral hand tremors..."
    }
  ],
  "triggers": [
    {
      "category": "EMOTIONAL_INTERNAL",
      "description": "Unstructured solitary evenings...",
      "impact": "HIGH",
      "isModifiable": true,
      "copingStrategy": "Turning on television..."
    }
  ],
  "previousInterventions": [
    {
      "type": "INPATIENT_DETOX",
      "modality": "Hospital Medical Detoxification",
      "startDate": "2024-03-12",
      "endDate": "2024-03-17",
      "durationWeeks": 0.7,
      "status": "COMPLETED",
      "outcome": "Successfully completed 5-day inpatient detox...",
      "barriers": "Relapsed on Day 14 post-discharge..."
    }
  ],
  "progressObservation": {
    "date": "2026-02-14",
    "readinessStage": "CONTEMPLATION",
    "behavioralSigns": "Fine bilateral postural tremors...",
    "mentalStatus": "Alert and oriented x4. Speech clear...",
    "physicalExam": "Bilateral postural hand tremor; mild scleral icterus...",
    "vitalSigns": { "bp": "142/92", "hr_bpm": 104 },
    "biomarkers": { "ast_u_l": 118, "alt_u_l": 56, "ast_alt_ratio": 2.1 },
    "progressNotes": "Day 4 of outpatient withdrawal monitoring...",
    "immediateGoals": "Complete medically supervised withdrawal taper...",
    "pedagogicalPoints": "Case P-001 highlights the crucial distinction between acamprosate and naltrexone..."
  },
  "suggestedQuestions": [
    "What does the WHO mhGAP guideline recommend for managing moderate-to-severe alcohol withdrawal and relapse prevention?",
    "How do acamprosate and oral naltrexone compare in efficacy according to the Cochrane 2025 review?",
    "Which psychosocial interventions show the highest adherence rates for patients returning after previous detox dropout?"
  ]
}
```

### 3. `GET /api/patients/{id}/timeline`
- **Purpose:** Populates a dedicated chronological event feed.
- **SQL Source:** `patient_data.patient_chronological_timeline_v`
- **Response Shape (JSON):** Array of unified chronological items sorted by `timelineDate` ascending.

---

## 4. Frontend Transition Steps (For Batch 03)

When Batch 03 introduces the FastAPI backend, the frontend integration will proceed in 3 clean, non-disruptive steps:

1. **Create `frontend/js/apiClient.js`:**
   - Centralizes all HTTP `fetch()` requests with error handling, timeout recovery, and mock fallback.
   ```javascript
   export async function fetchPatients() {
     try {
       const res = await fetch('/api/patients');
       if (!res.ok) throw new Error('API unavailable');
       return await res.json();
     } catch (err) {
       console.warn('Backend unavailable, falling back to mockData.js', err);
       return SYNTHETIC_PATIENTS;
     }
   }
   ```
2. **Update `frontend/js/state.js`:**
   - Change `activePatient` hydration from synchronous `SYNTHETIC_PATIENTS[0]` to an asynchronous `initAppState()` call that loads patients from `apiClient.js`.
   - Preserve all existing pub/sub events (`PATIENT_SELECTED`, `MODE_CHANGED`, `QUERY_SUBMITTED`).
3. **Preserve UI Components & Styling:**
   - All CSS class names (`.patient-card`, `.citation-badge`, `.badge-synthetic`, `.dossier-modal`) remain identical.
   - Zero structural changes needed in `frontend/index.html` or `frontend/css/`.
