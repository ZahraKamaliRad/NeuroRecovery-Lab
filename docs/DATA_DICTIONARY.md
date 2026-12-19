# NeuroRecovery Lab: Data Dictionary (Batch 02)

**Schema:** `patient_data`  
**Purpose:** Dedicated relational data model for 10 synthetic adult patient cases used exclusively for addiction-treatment research education.  
**Classification:** Fictional / Pedagogical Synthetic Construct. No real patients or clinical data.

---

## Architectural Isolation

To satisfy the requirement that patient data remains strictly segregated from research documents, auth users, sessions, and audit logs:
- **`patient_data`**: Hosts synthetic patient demographics, history events, substances, triggers, previous interventions, and clinical observations.
- **`research_corpus`** *(Batch 05/06)*: Hosts authorized research documents, text chunks, and pgvector embeddings.
- **`auth_users`** *(Batch 04)*: Hosts student and instructor Google OAuth identities and roles.
- **`student_sessions`** *(Batch 04/08)*: Hosts conversation sessions, questions, and message state.
- **`audit_logging`** *(Batch 09)*: Hosts immutable correlation IDs, query timestamps, and execution traces.

---

## Table Overview

| Table Name | Description | Primary Key | Foreign Keys |
| :--- | :--- | :--- | :--- |
| [`patients`](#1-patient_datapatients) | Core synthetic demographic, diagnostic, and clinical profile | `id` (VARCHAR) | None |
| [`patient_history_events`](#2-patient_datapatient_history_events) | Chronological life events, escalation milestones, and crises | `id` (UUID) | `patient_id` → `patients(id)` |
| [`substance_or_behavior_use`](#3-patient_datasubstance_or_behavior_use) | Substance and behavioral addiction patterns, dosages, and tolerance | `id` (UUID) | `patient_id` → `patients(id)` |
| [`triggers_and_risk_factors`](#4-patient_datatriggers_and_risk_factors) | Relapse triggers, internal/external cues, and modifiability | `id` (UUID) | `patient_id` → `patients(id)` |
| [`previous_interventions`](#5-patient_dataprevious_interventions) | Historical treatment trials, detox courses, pharmacotherapies, and outcomes | `id` (UUID) | `patient_id` → `patients(id)` |
| [`progress_observations`](#6-patient_dataprogress_observations) | Physical exam, mental status, biomarkers, vitals, and teaching notes | `id` (UUID) | `patient_id` → `patients(id)` |

---

## Detailed Table Specifications

### 1. `patient_data.patients`

Represents the core clinical orientation for each synthetic patient.

| Column Name | PostgreSQL Data Type | Nullable | Default | Constraints & Checks | Pedagogical / Clinical Purpose |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `id` | `VARCHAR(10)` | No | None | `PRIMARY KEY`, `~ '^P-[0-9]{3}$'` | Stable synthetic patient identifier (`P-001` through `P-010`). |
| `synthetic_name` | `VARCHAR(100)` | No | None | None | Fictional persona label with initials (e.g. "Alex M.") to avoid real-person confusion. |
| `age` | `SMALLINT` | No | None | `>= 18 AND <= 100` | Current chronological age. Confirms adult research population. |
| `gender` | `VARCHAR(30)` | No | None | None | Reported gender identity ("Male", "Female", "Non-binary"). |
| `occupation` | `VARCHAR(150)` | No | None | None | Occupational context influencing daily stress, schedule, and functional impact. |
| `primary_diagnosis` | `VARCHAR(150)` | No | None | None | Primary DSM-5 / ICD-11 addiction presentation. |
| `overall_severity` | `VARCHAR(30)` | No | None | `IN ('MILD', 'MODERATE', 'SEVERE', 'CRITICAL')` | Diagnostic severity tier based on symptom criteria count. |
| `readiness_stage` | `VARCHAR(30)` | No | None | `IN ('PRECONTEMPLATION', 'CONTEMPLATION', 'PREPARATION', 'ACTION', 'MAINTENANCE')` | Transtheoretical Model stage of change (Prochaska & DiClemente). |
| `brief_history_summary`| `TEXT` | No | None | None | High-level 1-sentence clinical trajectory summary. |
| `synthetic_background` | `TEXT` | No | None | None | Narrative background highlighting psychosocial environment and living conditions. |
| `social_context` | `TEXT` | No | None | None | Interpersonal relationships, family stability, and peer dynamics. |
| `living_situation` | `VARCHAR(150)` | No | None | None | Residential arrangement (e.g., "Solitary urban apartment", "Shared rental"). |
| `family_history_summary`| `TEXT` | Yes | `NULL` | Explicit missingness allowed | Documented familial or genetic history. Explicitly `NULL` or described as non-contributory when absent. |
| `legal_or_employment_risk`| `TEXT` | Yes | `NULL` | Explicit missingness allowed | Occupational probation, driver/bar license risk, or legal consequence. |
| `suggested_research_questions`| `JSONB` | No | `'[]'::jsonb` | Valid JSON array | Curated pedagogical questions linking this patient case to research literature. Stored as JSONB for dynamic UI chips. |
| `is_synthetic` | `BOOLEAN` | No | `TRUE` | `CHECK (is_synthetic = TRUE)` | Mandatory guardrail ensuring no live clinical records enter the educational system. |
| `synthetic_disclaimer` | `TEXT` | No | `'SYNTHETIC RECORD...'`| None | Human-readable disclaimer banner attached to all retrieved representations. |
| `created_at` | `TIMESTAMPTZ` | No | `CURRENT_TIMESTAMP` | None | Record creation timestamp. |
| `updated_at` | `TIMESTAMPTZ` | No | `CURRENT_TIMESTAMP` | None | Record update timestamp. |

---

### 2. `patient_data.patient_history_events`

Captures the longitudinal narrative milestones in the patient's addiction trajectory.

| Column Name | PostgreSQL Data Type | Nullable | Default | Constraints & Checks | Pedagogical / Clinical Purpose |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | No | `gen_random_uuid()` | `PRIMARY KEY` | Unique event identifier. |
| `patient_id` | `VARCHAR(10)` | No | None | `REFERENCES patients(id) ON DELETE CASCADE` | Associates event with synthetic patient. |
| `event_date` | `DATE` | No | None | None | Calendar date of occurrence, providing strict chronological sorting. |
| `patient_age_at_event` | `SMALLINT` | No | None | `>= 10 AND <= 100` | Patient's age at the time of the event, ensuring chronological consistency with birth year. |
| `event_type` | `VARCHAR(50)` | No | None | Controlled Vocabulary (see below) | Event category classification. |
| `title` | `VARCHAR(200)` | No | None | None | Short milestone title for UI timeline display. |
| `description` | `TEXT` | No | None | None | Detailed objective clinical summary of the milestone. |
| `severity_level` | `VARCHAR(30)` | No | None | `IN ('NONE', 'MILD', 'MODERATE', 'SEVERE', 'CRITICAL')` | Acuteness or medical severity of the event. |
| `source_of_information` | `VARCHAR(50)` | No | None | Controlled Vocabulary (see below) | Information provenance (patient self-report vs collateral records). |
| `is_synthetic` | `BOOLEAN` | No | `TRUE` | `CHECK (is_synthetic = TRUE)` | Synthetic record guardrail. |
| `created_at` | `TIMESTAMPTZ` | No | `CURRENT_TIMESTAMP` | None | Record timestamp. |

**`event_type` Controlled Vocabulary:**
- `ONSET`: First documented regular or problem use.
- `ESCALATION`: Notable shift in frequency, dose, or transition to higher potency / higher risk route.
- `LIFE_STRESSOR`: Significant external biopsychosocial disruption (divorce, injury, job loss).
- `MEDICAL_COMPLICATION`: Organ impairment, hyperalgesia, hyperemesis, or tissue damage.
- `OVERDOSE_RESCUE`: Acute emergency resuscitation (e.g., bystander naloxone).
- `PSYCHIATRIC_CRISIS`: Drug-induced psychosis, severe panic, or suicidal crisis.
- `ASSESSMENT`: Comprehensive clinical intake or research baseline presentation.
- `LEGAL_OR_DISCIPLINARY`: Workplace review, licensing board inquiry, or academic probation.
- `RELAPSE_EPISODE`: Resumption of substance use following an abstinence attempt.

**`source_of_information` Controlled Vocabulary:**
- `PATIENT_REPORT`, `CLINICAL_OBSERVATION`, `COLLATERAL_FAMILY`, `MEDICAL_RECORDS`, `PRESCRIPTION_MONITORING`, `UNKNOWN`.

---

### 3. `patient_data.substance_or_behavior_use`

Normalized table detailing specific substances or behavioral addiction modalities, consumption patterns, tolerance, and physical dependence.

| Column Name | PostgreSQL Data Type | Nullable | Default | Constraints & Checks | Pedagogical / Clinical Purpose |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | No | `gen_random_uuid()` | `PRIMARY KEY` | Unique substance profile identifier. |
| `patient_id` | `VARCHAR(10)` | No | None | `REFERENCES patients(id) ON DELETE CASCADE` | Foreign key referencing synthetic patient. |
| `substance_or_behavior_type` | `VARCHAR(80)` | No | None | None | Substance or behavioral entity (e.g. `ALCOHOL`, `ILLICIT_OPIOIDS_PRESSED_FENTANYL`, `ONLINE_SPORTS_BETTING`). |
| `is_primary` | `BOOLEAN` | No | `FALSE` | None | Indicates whether this is the principal presenting condition. |
| `pattern_of_use` | `TEXT` | No | None | None | Qualitative description of cadence (e.g. morning drinking, 72h binge cycles). |
| `frequency` | `VARCHAR(50)` | No | None | `IN ('DAILY', 'MULTIPLE_TIMES_DAILY', 'WEEKENDS_ONLY', 'EPISODIC_BINGE', 'CONTINUOUS_THROUGHOUT_DAY', 'UNKNOWN')` | Standardized frequency categorization. |
| `route_of_administration` | `VARCHAR(50)` | No | None | `IN ('ORAL', 'INHALATION_SMOKED', 'INHALATION_VAPORIZED', 'INTRANASAL', 'INTRAVENOUS', 'DIGITAL_APP', 'NOT_APPLICABLE')` | Route of delivery, highlighting pharmacological pharmacokinetics. |
| `typical_daily_dose_or_duration` | `VARCHAR(150)` | No | None | None | Typical volume (e.g. "14-18 standard units", "80-120mg", "12-16 hours/day"). |
| `age_of_onset` | `SMALLINT` | No | None | `>= 10 AND <= 100` | Chronological age when usage began. |
| `years_of_regular_use` | `NUMERIC(4, 1)` | No | None | `>= 0` | Cumulative duration of active consumption. |
| `physical_tolerance_reported` | `BOOLEAN` | No | None | None | Indicates neurobiological tolerance (requiring higher dose for same effect). |
| `withdrawal_symptoms_description` | `TEXT` | Yes | `NULL` | Explicit missingness allowed | Documented autonomic, somatic, or psychological withdrawal signs. |
| `last_used_date` | `DATE` | Yes | `NULL` | Explicit missingness allowed | Most recent documented episode of consumption. |
| `is_synthetic` | `BOOLEAN` | No | `TRUE` | `CHECK (is_synthetic = TRUE)` | Synthetic record guardrail. |
| `created_at` | `TIMESTAMPTZ` | No | `CURRENT_TIMESTAMP` | None | Record timestamp. |

---

### 4. `patient_data.triggers_and_risk_factors`

Captures relapse triggers, psychological cues, and environmental vulnerabilities.

| Column Name | PostgreSQL Data Type | Nullable | Default | Constraints & Checks | Pedagogical / Clinical Purpose |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | No | `gen_random_uuid()` | `PRIMARY KEY` | Unique trigger identifier. |
| `patient_id` | `VARCHAR(10)` | No | None | `REFERENCES patients(id) ON DELETE CASCADE` | Foreign key referencing synthetic patient. |
| `category` | `VARCHAR(50)` | No | None | Controlled Vocabulary (see below) | High-level trigger classification. |
| `trigger_description` | `TEXT` | No | None | None | Specific situation, feeling, cue, or environmental stimulus. |
| `impact_level` | `VARCHAR(30)` | No | None | `IN ('HIGH', 'MODERATE', 'LOW')` | Potency of cue in precipitating cravings or relapse. |
| `is_modifiable` | `BOOLEAN` | No | None | None | Distinguishes modifiable factors (e.g. taking an alternate route) from non-modifiable ones (e.g. weather shifts). |
| `coping_strategy_attempted` | `TEXT` | Yes | `NULL` | Explicit missingness allowed | Past coping mechanism tried by patient; explicit `NULL` when unassessed. |
| `notes` | `TEXT` | Yes | `NULL` | Explicit missingness allowed | Additional clinical observation regarding conditioning. |
| `is_synthetic` | `BOOLEAN` | No | `TRUE` | `CHECK (is_synthetic = TRUE)` | Synthetic record guardrail. |
| `created_at` | `TIMESTAMPTZ` | No | `CURRENT_TIMESTAMP` | None | Record timestamp. |

**`category` Controlled Vocabulary:**
- `ENVIRONMENTAL`, `EMOTIONAL_INTERNAL`, `OCCUPATIONAL_WORK`, `SOCIAL_PEER`, `BIOLOGICAL_PHYSICAL`, `FINANCIAL`, `FAMILIAL`.

---

### 5. `patient_data.previous_interventions`

Documents past treatment attempts, pharmacological trials, mutual-help engagement, and specific causes for dropout or relapse.

| Column Name | PostgreSQL Data Type | Nullable | Default | Constraints & Checks | Pedagogical / Clinical Purpose |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | No | `gen_random_uuid()` | `PRIMARY KEY` | Unique intervention identifier. |
| `patient_id` | `VARCHAR(10)` | No | None | `REFERENCES patients(id) ON DELETE CASCADE` | Foreign key referencing synthetic patient. |
| `intervention_type` | `VARCHAR(60)` | No | None | Controlled Vocabulary (see below) | Modality classification. |
| `modality_or_medication` | `VARCHAR(200)` | No | None | None | Specific treatment protocol or pharmacotherapy (e.g. "Hospital Medical Detox", "Disulfiram 250mg"). |
| `approx_start_date` | `DATE` | Yes | `NULL` | Explicit missingness allowed | Initiation date of intervention. |
| `approx_end_date` | `DATE` | Yes | `NULL` | `>= approx_start_date` | Termination or discharge date. |
| `duration_weeks` | `NUMERIC(6, 1)` | Yes | `NULL` | `NULL` or `>= 0` | Duration of active participation in weeks. |
| `completion_status` | `VARCHAR(50)` | No | None | Controlled Vocabulary (see below) | Adherence status. |
| `reported_outcome` | `TEXT` | No | None | None | Immediate clinical outcome upon discharge or discontinuation. |
| `perceived_barriers_or_reasons_for_relapse` | `TEXT` | Yes | `NULL` | Explicit missingness allowed | Critical learning point explaining why relapse occurred (e.g. lack of psychosocial follow-up). |
| `is_synthetic` | `BOOLEAN` | No | `TRUE` | `CHECK (is_synthetic = TRUE)` | Synthetic record guardrail. |
| `created_at` | `TIMESTAMPTZ` | No | `CURRENT_TIMESTAMP` | None | Record timestamp. |

**`intervention_type` Controlled Vocabulary:**
- `INPATIENT_DETOX`, `RESIDENTIAL_REHAB`, `OUTPATIENT_CBT`, `MOTIVATIONAL_INTERVIEWING`, `PHARMACOTHERAPY`, `MUTUAL_HELP_GROUP`, `PHYSICAL_THERAPY`, `EMERGENCY_RESCUE`, `FAMILY_COUNSELING`, `SELF_GUIDED_TAPER`, `EXECUTIVE_PSYCHOTHERAPY`, `DIGITAL_SELF_EXCLUSION`.

**`completion_status` Controlled Vocabulary:**
- `COMPLETED`, `DISCONTINUED_PREMATURELY`, `ATTENDED_FEW_SESSIONS`, `EMERGENCY_ONLY`, `ACTIVE`, `UNKNOWN`.

---

### 6. `patient_data.progress_observations`

Stores current and periodic objective clinical assessments, physical exam signs, laboratory panels, and educational discussion points.

| Column Name | PostgreSQL Data Type | Nullable | Default | Constraints & Checks | Pedagogical / Clinical Purpose |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | No | `gen_random_uuid()` | `PRIMARY KEY` | Unique observation identifier. |
| `patient_id` | `VARCHAR(10)` | No | None | `REFERENCES patients(id) ON DELETE CASCADE` | Foreign key referencing synthetic patient. |
| `observation_date` | `DATE` | No | None | None | Date of clinical observation. |
| `readiness_stage` | `VARCHAR(30)` | No | None | `IN ('PRECONTEMPLATION', 'CONTEMPLATION', 'PREPARATION', 'ACTION', 'MAINTENANCE')` | Evaluated stage of change during this specific visit. |
| `observed_behavioral_signs` | `TEXT` | No | None | None | Direct observable physical and behavioral cues (e.g. tremors, speech cadence, sniffing). |
| `mental_status_exam_summary` | `TEXT` | No | None | None | Formal psychiatric mental status exam (Orientation, Mood, Affect, Thought, Insight, Judgment). |
| `physical_exam_findings` | `TEXT` | No | None | None | Targeted physical exam (pupils, abdomen, nasal mucosa, joint crepitus, skin lesions). |
| `vital_signs` | `JSONB` | Yes | `NULL` | Valid JSON object or `NULL` | Vital sign panel (`bp`, `hr_bpm`, `rr`, `temp_c`). Stored as JSONB to accommodate varying clinical measurements. Explicitly `NULL` if not taken. |
| `biomarkers_or_lab_findings` | `JSONB` | Yes | `NULL` | Valid JSON object or `NULL` | Quantitative or qualitative laboratory panels (e.g. liver enzymes AST/ALT, urine tox screen). Explicitly `NULL` if not clinically indicated (e.g., behavioral gaming disorder). |
| `current_progress_notes` | `TEXT` | No | None | None | Clinical summary of recent trajectory and current status. |
| `immediate_goals` | `TEXT` | No | None | None | Short-term behavioral and stabilization objectives agreed upon with patient. |
| `pedagogical_discussion_points` | `TEXT` | No | None | None | Educational notes linking this case's specific clinical presentation to authorized guidelines (WHO mhGAP, Cochrane, NIDA). |
| `is_synthetic` | `BOOLEAN` | No | `TRUE` | `CHECK (is_synthetic = TRUE)` | Synthetic record guardrail. |
| `created_at` | `TIMESTAMPTZ` | No | `CURRENT_TIMESTAMP` | None | Record timestamp. |

---

## Justification for JSONB vs Normalized Columns

1. **`patients.suggested_research_questions` (JSONB Array):**
   - *Rationale:* Research questions are ordered, pedagogical query suggestions rendered directly as interactive UI chips in the consultation chat. They do not have relational children and are always retrieved as a single set for a patient. JSONB allows fast indexing via GIN (`idx_patients_questions_gin`) without creating an unnecessary join table.
2. **`progress_observations.vital_signs` (JSONB Object):**
   - *Rationale:* Clinical visits capture heterogeneous vital signs (e.g., blood pressure and heart rate during alcohol or opioid withdrawal, whereas behavioral cases may only record resting heart rate or none at all). A structured JSON document (`{"bp": "142/92", "hr_bpm": 104}`) avoids sparse, mostly-empty columns across varied case presentations.
3. **`progress_observations.biomarkers_or_lab_findings` (JSONB Object):**
   - *Rationale:* Different addictions require fundamentally distinct laboratory markers. An alcohol case tracks liver chemistry (`ast_alt_ratio`, `ggt_u_l`), an opioid case tracks immunoassay and mass spectrometry drug panels (`urine_tox_screen`), and a behavioral gaming case has no drug screen indicated. JSONB provides flexible, schema-validated document storage with GIN searchability (`idx_progress_biomarkers_gin`).

All other core clinical entities (demographics, events, substances, triggers, interventions, observations) are **strictly normalized** with relational foreign keys, referential integrity cascades, and indexed B-tree columns.

---

## Controlled Enums and Vocabularies

### Transtheoretical Model (Stages of Change)
- `PRECONTEMPLATION`: Not currently intending to take action; denial or lack of awareness of harmful consequences (e.g. P-009).
- `CONTEMPLATION`: Aware that a problem exists and seriously considering change, but ambivalent or struggling with barriers (e.g. P-001, P-003, P-004, P-008, P-010).
- `PREPARATION`: Intending to take action in the immediate future; actively seeking clinical evaluation or treatment plans (e.g. P-002, P-006, P-007).
- `ACTION`: Actively modifying behavior, experiences, or environment to overcome challenges (e.g. P-005).
- `MAINTENANCE`: Sustaining behavior change and working to prevent relapse over extended durations.

---

## Conventions for Missing and Unknown Values

In real clinical records, complete certainty does not always exist. The database models this honestly and explicitly:
1. **Unassessed or Absent History:** Documented as `NULL` in nullable fields (e.g. `family_history_summary = NULL` or `'Non-contributory'`, `legal_or_employment_risk = NULL`).
2. **Non-applicable Laboratory Tests:** Stored as `NULL` in `biomarkers_or_lab_findings` (e.g., behavioral gaming disorder has no drug toxicology panel indicated).
3. **Unknown Information Source:** The controlled vocabulary for `source_of_information` includes an explicit `'UNKNOWN'` option.
4. **Discontinuation Barriers:** When an intervention was completed or reasons for discontinuation were unstated, `perceived_barriers_or_reasons_for_relapse` is explicitly `NULL`.
