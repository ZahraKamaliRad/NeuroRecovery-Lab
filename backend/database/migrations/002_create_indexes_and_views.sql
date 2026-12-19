-- ============================================================================
-- NeuroRecovery Lab - PostgreSQL Migration 002
-- Description: Create indexes, constraints, and pedagogical views
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Foreign Key Performance Indexes (B-tree)
-- ----------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_events_patient_id 
    ON patient_data.patient_history_events(patient_id);

CREATE INDEX IF NOT EXISTS idx_substance_patient_id 
    ON patient_data.substance_or_behavior_use(patient_id);

CREATE INDEX IF NOT EXISTS idx_triggers_patient_id 
    ON patient_data.triggers_and_risk_factors(patient_id);

CREATE INDEX IF NOT EXISTS idx_interventions_patient_id 
    ON patient_data.previous_interventions(patient_id);

CREATE INDEX IF NOT EXISTS idx_progress_patient_id 
    ON patient_data.progress_observations(patient_id);

-- ----------------------------------------------------------------------------
-- 2. Chronological & Date Indexes
-- ----------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_events_date 
    ON patient_data.patient_history_events(event_date);

CREATE INDEX IF NOT EXISTS idx_interventions_start_date 
    ON patient_data.previous_interventions(approx_start_date);

CREATE INDEX IF NOT EXISTS idx_progress_date 
    ON patient_data.progress_observations(observation_date);

-- ----------------------------------------------------------------------------
-- 3. Filter & Categorical Lookup Indexes
-- ----------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_patients_severity 
    ON patient_data.patients(overall_severity);

CREATE INDEX IF NOT EXISTS idx_patients_readiness 
    ON patient_data.patients(readiness_stage);

CREATE INDEX IF NOT EXISTS idx_substance_type 
    ON patient_data.substance_or_behavior_use(substance_or_behavior_type);

CREATE INDEX IF NOT EXISTS idx_triggers_category 
    ON patient_data.triggers_and_risk_factors(category);

CREATE INDEX IF NOT EXISTS idx_interventions_type 
    ON patient_data.previous_interventions(intervention_type);

-- ----------------------------------------------------------------------------
-- 4. JSONB Inverted (GIN) Indexes
-- ----------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_patients_questions_gin 
    ON patient_data.patients USING gin (suggested_research_questions);

CREATE INDEX IF NOT EXISTS idx_progress_biomarkers_gin 
    ON patient_data.progress_observations USING gin (biomarkers_or_lab_findings);

CREATE INDEX IF NOT EXISTS idx_progress_vitals_gin 
    ON patient_data.progress_observations USING gin (vital_signs);

-- ----------------------------------------------------------------------------
-- 5. View: patient_data.patient_profile_v
-- Provides a consolidated profile joining patient header with primary substance,
-- counts of risk factors, and intervention history
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW patient_data.patient_profile_v AS
SELECT 
    p.id,
    p.synthetic_name,
    p.age,
    p.gender,
    p.occupation,
    p.primary_diagnosis,
    p.overall_severity,
    p.readiness_stage,
    p.brief_history_summary,
    p.synthetic_background,
    p.social_context,
    p.living_situation,
    p.family_history_summary,
    p.legal_or_employment_risk,
    p.suggested_research_questions,
    p.is_synthetic,
    p.synthetic_disclaimer,
    -- Aggregated Primary Substance Info
    s.substance_or_behavior_type AS primary_substance,
    s.typical_daily_dose_or_duration AS primary_consumption_pattern,
    s.route_of_administration AS primary_route,
    s.years_of_regular_use AS primary_years_use,
    s.withdrawal_symptoms_description AS primary_withdrawal_signs,
    -- Counts of related records
    COALESCE(e_cnt.event_count, 0) AS total_history_events,
    COALESCE(t_cnt.trigger_count, 0) AS total_documented_triggers,
    COALESCE(i_cnt.intervention_count, 0) AS total_previous_interventions,
    -- Latest Observation Date
    latest_obs.latest_observation_date,
    p.created_at,
    p.updated_at
FROM patient_data.patients p
LEFT JOIN patient_data.substance_or_behavior_use s 
    ON p.id = s.patient_id AND s.is_primary = TRUE
LEFT JOIN (
    SELECT patient_id, COUNT(*) AS event_count 
    FROM patient_data.patient_history_events 
    GROUP BY patient_id
) e_cnt ON p.id = e_cnt.patient_id
LEFT JOIN (
    SELECT patient_id, COUNT(*) AS trigger_count 
    FROM patient_data.triggers_and_risk_factors 
    GROUP BY patient_id
) t_cnt ON p.id = t_cnt.patient_id
LEFT JOIN (
    SELECT patient_id, COUNT(*) AS intervention_count 
    FROM patient_data.previous_interventions 
    GROUP BY patient_id
) i_cnt ON p.id = i_cnt.patient_id
LEFT JOIN (
    SELECT patient_id, MAX(observation_date) AS latest_observation_date 
    FROM patient_data.progress_observations 
    GROUP BY patient_id
) latest_obs ON p.id = latest_obs.patient_id;

COMMENT ON VIEW patient_data.patient_profile_v IS 'Aggregated patient profile view joining demographic, primary substance, and record counts.';

-- ----------------------------------------------------------------------------
-- 6. View: patient_data.patient_chronological_timeline_v
-- Unifies history events, previous interventions, and progress observations
-- into a single coherent chronological timeline per patient
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW patient_data.patient_chronological_timeline_v AS
SELECT 
    patient_id,
    event_date AS timeline_date,
    patient_age_at_event AS patient_age,
    'HISTORY_EVENT' AS timeline_category,
    event_type AS specific_type,
    title,
    description AS summary_content,
    severity_level,
    source_of_information,
    is_synthetic
FROM patient_data.patient_history_events

UNION ALL

SELECT 
    patient_id,
    COALESCE(approx_start_date, '2000-01-01'::DATE) AS timeline_date,
    NULL::SMALLINT AS patient_age,
    'INTERVENTION' AS timeline_category,
    intervention_type AS specific_type,
    modality_or_medication AS title,
    ('Status: ' || completion_status || '. Outcome: ' || reported_outcome || COALESCE('. Barriers: ' || perceived_barriers_or_reasons_for_relapse, '')) AS summary_content,
    'NONE' AS severity_level,
    'TREATMENT_RECORD' AS source_of_information,
    is_synthetic
FROM patient_data.previous_interventions

UNION ALL

SELECT 
    patient_id,
    observation_date AS timeline_date,
    NULL::SMALLINT AS patient_age,
    'PROGRESS_OBSERVATION' AS timeline_category,
    ('READINESS_' || readiness_stage) AS specific_type,
    'Clinical Progress & Examination' AS title,
    (current_progress_notes || ' Behavioral signs: ' || observed_behavioral_signs) AS summary_content,
    'NONE' AS severity_level,
    'CLINICAL_OBSERVATION' AS source_of_information,
    is_synthetic
FROM patient_data.progress_observations

ORDER BY patient_id, timeline_date ASC;

COMMENT ON VIEW patient_data.patient_chronological_timeline_v IS 'Chronologically unified audit timeline spanning history events, treatment interventions, and clinical observations.';

-- ----------------------------------------------------------------------------
-- 7. View: patient_data.patient_rag_context_v
-- Pre-formats synthetic clinical facts for retrieval-augmented generation (RAG) prompts
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW patient_data.patient_rag_context_v AS
SELECT 
    p.id AS patient_id,
    p.synthetic_name,
    p.primary_diagnosis,
    p.overall_severity,
    p.readiness_stage,
    (
        '[PATIENT FACT: SYNTHETIC CASE ' || p.id || ']' || E'\n' ||
        'Name: ' || p.synthetic_name || ' | Age: ' || p.age || ' | Gender: ' || p.gender || ' | Occupation: ' || p.occupation || E'\n' ||
        'Diagnosis: ' || p.primary_diagnosis || ' (' || p.overall_severity || ' severity)' || E'\n' ||
        'Readiness Stage: ' || p.readiness_stage || E'\n' ||
        'Brief History: ' || p.brief_history_summary || E'\n' ||
        'Living Situation & Social Context: ' || p.social_context || E'\n' ||
        'Legal / Occupational Risks: ' || COALESCE(p.legal_or_employment_risk, 'None documented') || E'\n' ||
        'Family History: ' || COALESCE(p.family_history_summary, 'No formal family psychiatric history documented') || E'\n' ||
        'Primary Substance / Modality: ' || COALESCE(s.substance_or_behavior_type, 'Not specified') || ' (Typical: ' || COALESCE(s.typical_daily_dose_or_duration, 'N/A') || ')' || E'\n' ||
        'Withdrawal / Physical Dependence: ' || COALESCE(s.withdrawal_symptoms_description, 'None reported') || E'\n' ||
        'Current Observations: ' || COALESCE(obs.observed_behavioral_signs, 'Pending evaluation') || E'\n' ||
        'Current Medical / Lab Findings: ' || COALESCE(obs.biomarkers_or_lab_findings::text, 'No abnormal biomarkers recorded')
    ) AS rag_context_text
FROM patient_data.patients p
LEFT JOIN patient_data.substance_or_behavior_use s 
    ON p.id = s.patient_id AND s.is_primary = TRUE
LEFT JOIN (
    SELECT DISTINCT ON (patient_id) 
        patient_id, 
        observed_behavioral_signs, 
        biomarkers_or_lab_findings
    FROM patient_data.progress_observations
    ORDER BY patient_id, observation_date DESC
) obs ON p.id = obs.patient_id;

COMMENT ON VIEW patient_data.patient_rag_context_v IS 'Synthesized plain-text fact blocks formatted for direct injection into RAG prompt templates.';
