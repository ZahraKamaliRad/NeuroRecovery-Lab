-- ============================================================================
-- NeuroRecovery Lab - PostgreSQL Migration 001
-- Description: Create dedicated patient_data schema and normalized tables
-- Context: Educational research tool for psychology students studying addiction treatment
-- Safety: All records are strictly synthetic teaching constructs (P-001 through P-010).
-- ============================================================================

-- Ensure pgcrypto is available for gen_random_uuid() if needed
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- 1. Create dedicated schema to isolate patient records from auth, docs, sessions & logs
CREATE SCHEMA IF NOT EXISTS patient_data;

COMMENT ON SCHEMA patient_data IS 'Isolated schema for synthetic educational patient profiles, history, and observations. Strictly segregated from research corpus, users, sessions, and audit logs.';

-- ----------------------------------------------------------------------------
-- Table 1: patient_data.patients
-- Core synthetic patient demographic, diagnostic, and clinical orientation
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS patient_data.patients (
    id VARCHAR(10) PRIMARY KEY,
    synthetic_name VARCHAR(100) NOT NULL,
    age SMALLINT NOT NULL,
    gender VARCHAR(30) NOT NULL,
    occupation VARCHAR(150) NOT NULL,
    primary_diagnosis VARCHAR(150) NOT NULL,
    overall_severity VARCHAR(30) NOT NULL,
    readiness_stage VARCHAR(30) NOT NULL,
    brief_history_summary TEXT NOT NULL,
    synthetic_background TEXT NOT NULL,
    social_context TEXT NOT NULL,
    living_situation VARCHAR(150) NOT NULL,
    family_history_summary TEXT,
    legal_or_employment_risk TEXT,
    suggested_research_questions JSONB NOT NULL DEFAULT '[]'::jsonb,
    is_synthetic BOOLEAN NOT NULL DEFAULT TRUE,
    synthetic_disclaimer TEXT NOT NULL DEFAULT 'SYNTHETIC RECORD: Created exclusively for addiction-treatment research education. Not a real patient, medical record, or clinical prescription.',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Constraints
    CONSTRAINT chk_patients_id_format CHECK (id ~ '^P-[0-9]{3}$'),
    CONSTRAINT chk_patients_age_range CHECK (age >= 18 AND age <= 100),
    CONSTRAINT chk_patients_synthetic_flag CHECK (is_synthetic = TRUE),
    CONSTRAINT chk_patients_severity CHECK (overall_severity IN ('MILD', 'MODERATE', 'SEVERE', 'CRITICAL')),
    CONSTRAINT chk_patients_readiness_stage CHECK (readiness_stage IN ('PRECONTEMPLATION', 'CONTEMPLATION', 'PREPARATION', 'ACTION', 'MAINTENANCE'))
);

COMMENT ON TABLE patient_data.patients IS 'Core demographic and diagnostic profile for synthetic educational addiction cases.';
COMMENT ON COLUMN patient_data.patients.id IS 'Stable synthetic identifier (e.g. P-001 to P-010).';
COMMENT ON COLUMN patient_data.patients.readiness_stage IS 'Transtheoretical Model stage of change (Prochaska & DiClemente).';
COMMENT ON COLUMN patient_data.patients.suggested_research_questions IS 'JSON array of high-yield pedagogical research questions linking this case to clinical guidelines.';
COMMENT ON COLUMN patient_data.patients.is_synthetic IS 'Mandatory boolean flag enforcing synthetic status for data safety.';

-- ----------------------------------------------------------------------------
-- Table 2: patient_data.patient_history_events
-- Chronological milestones, life events, escalation points, and crises
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS patient_data.patient_history_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id VARCHAR(10) NOT NULL REFERENCES patient_data.patients(id) ON DELETE CASCADE,
    event_date DATE NOT NULL,
    patient_age_at_event SMALLINT NOT NULL,
    event_type VARCHAR(50) NOT NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    severity_level VARCHAR(30) NOT NULL,
    source_of_information VARCHAR(50) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Constraints
    CONSTRAINT chk_events_age_range CHECK (patient_age_at_event >= 10 AND patient_age_at_event <= 100),
    CONSTRAINT chk_events_synthetic_flag CHECK (is_synthetic = TRUE),
    CONSTRAINT chk_events_severity CHECK (severity_level IN ('NONE', 'MILD', 'MODERATE', 'SEVERE', 'CRITICAL')),
    CONSTRAINT chk_events_type CHECK (event_type IN (
        'ONSET',
        'ESCALATION',
        'LIFE_STRESSOR',
        'MEDICAL_COMPLICATION',
        'OVERDOSE_RESCUE',
        'PSYCHIATRIC_CRISIS',
        'ASSESSMENT',
        'LEGAL_OR_DISCIPLINARY',
        'RELAPSE_EPISODE'
    )),
    CONSTRAINT chk_events_source CHECK (source_of_information IN (
        'PATIENT_REPORT',
        'CLINICAL_OBSERVATION',
        'COLLATERAL_FAMILY',
        'MEDICAL_RECORDS',
        'PRESCRIPTION_MONITORING',
        'UNKNOWN'
    ))
);

COMMENT ON TABLE patient_data.patient_history_events IS 'Discrete chronological events in the patient addiction and life trajectory.';
COMMENT ON COLUMN patient_data.patient_history_events.patient_age_at_event IS 'Age of the synthetic patient when this specific event took place.';

-- ----------------------------------------------------------------------------
-- Table 3: patient_data.substance_or_behavior_use
-- Specific substances or behavioral addiction modalities, usage patterns, and tolerance
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS patient_data.substance_or_behavior_use (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id VARCHAR(10) NOT NULL REFERENCES patient_data.patients(id) ON DELETE CASCADE,
    substance_or_behavior_type VARCHAR(80) NOT NULL,
    is_primary BOOLEAN NOT NULL DEFAULT FALSE,
    pattern_of_use TEXT NOT NULL,
    frequency VARCHAR(50) NOT NULL,
    route_of_administration VARCHAR(50) NOT NULL,
    typical_daily_dose_or_duration VARCHAR(150) NOT NULL,
    age_of_onset SMALLINT NOT NULL,
    years_of_regular_use NUMERIC(4, 1) NOT NULL,
    physical_tolerance_reported BOOLEAN NOT NULL,
    withdrawal_symptoms_description TEXT,
    last_used_date DATE,
    is_synthetic BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Constraints
    CONSTRAINT chk_substance_onset_age CHECK (age_of_onset >= 10 AND age_of_onset <= 100),
    CONSTRAINT chk_substance_years_use CHECK (years_of_regular_use >= 0),
    CONSTRAINT chk_substance_synthetic_flag CHECK (is_synthetic = TRUE),
    CONSTRAINT chk_substance_frequency CHECK (frequency IN (
        'DAILY',
        'MULTIPLE_TIMES_DAILY',
        'WEEKENDS_ONLY',
        'EPISODIC_BINGE',
        'CONTINUOUS_THROUGHOUT_DAY',
        'UNKNOWN'
    )),
    CONSTRAINT chk_substance_route CHECK (route_of_administration IN (
        'ORAL',
        'INHALATION_SMOKED',
        'INHALATION_VAPORIZED',
        'INTRANASAL',
        'INTRAVENOUS',
        'DIGITAL_APP',
        'NOT_APPLICABLE'
    ))
);

COMMENT ON TABLE patient_data.substance_or_behavior_use IS 'Detailed substance or behavioral addiction profiles for each synthetic patient.';

-- ----------------------------------------------------------------------------
-- Table 4: patient_data.triggers_and_risk_factors
-- Documented internal and external cues, environmental stressors, and risk profiles
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS patient_data.triggers_and_risk_factors (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id VARCHAR(10) NOT NULL REFERENCES patient_data.patients(id) ON DELETE CASCADE,
    category VARCHAR(50) NOT NULL,
    trigger_description TEXT NOT NULL,
    impact_level VARCHAR(30) NOT NULL,
    is_modifiable BOOLEAN NOT NULL,
    coping_strategy_attempted TEXT,
    notes TEXT,
    is_synthetic BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Constraints
    CONSTRAINT chk_triggers_synthetic_flag CHECK (is_synthetic = TRUE),
    CONSTRAINT chk_triggers_impact CHECK (impact_level IN ('HIGH', 'MODERATE', 'LOW')),
    CONSTRAINT chk_triggers_category CHECK (category IN (
        'ENVIRONMENTAL',
        'EMOTIONAL_INTERNAL',
        'OCCUPATIONAL_WORK',
        'SOCIAL_PEER',
        'BIOLOGICAL_PHYSICAL',
        'FINANCIAL',
        'FAMILIAL'
    ))
);

COMMENT ON TABLE patient_data.triggers_and_risk_factors IS 'Psychological, biological, and environmental relapse triggers and risk variables.';

-- ----------------------------------------------------------------------------
-- Table 5: patient_data.previous_interventions
-- Historical treatment trials, detox admissions, pharmacotherapies, and outcomes
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS patient_data.previous_interventions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id VARCHAR(10) NOT NULL REFERENCES patient_data.patients(id) ON DELETE CASCADE,
    intervention_type VARCHAR(60) NOT NULL,
    modality_or_medication VARCHAR(200) NOT NULL,
    approx_start_date DATE,
    approx_end_date DATE,
    duration_weeks NUMERIC(6, 1),
    completion_status VARCHAR(50) NOT NULL,
    reported_outcome TEXT NOT NULL,
    perceived_barriers_or_reasons_for_relapse TEXT,
    is_synthetic BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Constraints
    CONSTRAINT chk_interventions_synthetic_flag CHECK (is_synthetic = TRUE),
    CONSTRAINT chk_interventions_type CHECK (intervention_type IN (
        'INPATIENT_DETOX',
        'RESIDENTIAL_REHAB',
        'OUTPATIENT_CBT',
        'MOTIVATIONAL_INTERVIEWING',
        'PHARMACOTHERAPY',
        'MUTUAL_HELP_GROUP',
        'PHYSICAL_THERAPY',
        'EMERGENCY_RESCUE',
        'FAMILY_COUNSELING',
        'SELF_GUIDED_TAPER',
        'EXECUTIVE_PSYCHOTHERAPY',
        'DIGITAL_SELF_EXCLUSION'
    )),
    CONSTRAINT chk_interventions_status CHECK (completion_status IN (
        'COMPLETED',
        'DISCONTINUED_PREMATURELY',
        'ATTENDED_FEW_SESSIONS',
        'EMERGENCY_ONLY',
        'ACTIVE',
        'UNKNOWN'
    )),
    CONSTRAINT chk_interventions_date_order CHECK (
        approx_start_date IS NULL OR approx_end_date IS NULL OR approx_end_date >= approx_start_date
    )
);

COMMENT ON TABLE patient_data.previous_interventions IS 'Prior treatment attempts, detox courses, pharmacotherapies, and dropout/relapse factors.';

-- ----------------------------------------------------------------------------
-- Table 6: patient_data.progress_observations
-- Clinical examination findings, readiness staging, lab signs, and study notes
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS patient_data.progress_observations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id VARCHAR(10) NOT NULL REFERENCES patient_data.patients(id) ON DELETE CASCADE,
    observation_date DATE NOT NULL,
    readiness_stage VARCHAR(30) NOT NULL,
    observed_behavioral_signs TEXT NOT NULL,
    mental_status_exam_summary TEXT NOT NULL,
    physical_exam_findings TEXT NOT NULL,
    vital_signs JSONB,
    biomarkers_or_lab_findings JSONB,
    current_progress_notes TEXT NOT NULL,
    immediate_goals TEXT NOT NULL,
    pedagogical_discussion_points TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Constraints
    CONSTRAINT chk_progress_synthetic_flag CHECK (is_synthetic = TRUE),
    CONSTRAINT chk_progress_readiness CHECK (readiness_stage IN (
        'PRECONTEMPLATION',
        'CONTEMPLATION',
        'PREPARATION',
        'ACTION',
        'MAINTENANCE'
    ))
);

COMMENT ON TABLE patient_data.progress_observations IS 'Current and periodic observational assessments, physical signs, and pedagogical teaching notes.';
