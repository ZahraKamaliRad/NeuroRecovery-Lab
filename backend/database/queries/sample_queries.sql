-- ============================================================================
-- NeuroRecovery Lab - Sample SQL Queries (Batch 02)
-- Description: Core queries for retrieving synthetic patient profiles, chronological
--              timelines, risk factors, previous interventions, and RAG context.
-- Schema: patient_data
-- Note: All records are strictly synthetic teaching constructs (P-001 through P-010).
-- ============================================================================

-- ----------------------------------------------------------------------------
-- Query 1: Comprehensive Patient Profile Dossier
-- Purpose: Retrieves complete clinical orientation for a given patient (e.g. 'P-001')
--          matching the frontend Case Dossier view.
-- ----------------------------------------------------------------------------
SELECT 
    p.id AS patient_id,
    p.synthetic_name,
    p.age,
    p.gender,
    p.occupation,
    p.primary_diagnosis,
    p.overall_severity,
    p.readiness_stage,
    p.living_situation,
    p.social_context,
    p.brief_history_summary,
    p.synthetic_background,
    p.family_history_summary,
    p.legal_or_employment_risk,
    p.is_synthetic,
    p.synthetic_disclaimer,
    -- Primary Substance / Behavioral Addiction details
    sub.substance_or_behavior_type AS primary_substance_type,
    sub.pattern_of_use,
    sub.frequency,
    sub.route_of_administration,
    sub.typical_daily_dose_or_duration,
    sub.age_of_onset,
    sub.years_of_regular_use,
    sub.physical_tolerance_reported,
    sub.withdrawal_symptoms_description,
    -- Latest Observation Details
    latest_obs.observation_date AS latest_evaluation_date,
    latest_obs.observed_behavioral_signs,
    latest_obs.mental_status_exam_summary,
    latest_obs.physical_exam_findings,
    latest_obs.vital_signs,
    latest_obs.biomarkers_or_lab_findings,
    latest_obs.current_progress_notes,
    latest_obs.immediate_goals,
    latest_obs.pedagogical_discussion_points
FROM patient_data.patients p
LEFT JOIN patient_data.substance_or_behavior_use sub 
    ON p.id = sub.patient_id AND sub.is_primary = TRUE
LEFT JOIN (
    SELECT DISTINCT ON (patient_id) *
    FROM patient_data.progress_observations
    ORDER BY patient_id, observation_date DESC
) latest_obs ON p.id = latest_obs.patient_id
WHERE p.id = 'P-001';


-- ----------------------------------------------------------------------------
-- Query 2: Chronological Patient History / Event Timeline
-- Purpose: Retrieves the unified chronological trajectory of events, interventions,
--          and observations for a patient (e.g. 'P-002'), ordered from past to present.
-- ----------------------------------------------------------------------------
SELECT 
    patient_id,
    timeline_date,
    patient_age,
    timeline_category,
    specific_type,
    title,
    summary_content,
    severity_level,
    source_of_information
FROM patient_data.patient_chronological_timeline_v
WHERE patient_id = 'P-002'
ORDER BY timeline_date ASC;


-- ----------------------------------------------------------------------------
-- Query 3: Patient Triggers and Risk Factor Assessment
-- Purpose: Inspects all internal, external, occupational, and environmental triggers
--          for a patient (e.g. 'P-005' Problem Gambling), prioritized by impact.
-- ----------------------------------------------------------------------------
SELECT 
    t.patient_id,
    t.category AS trigger_category,
    t.trigger_description,
    t.impact_level,
    t.is_modifiable,
    COALESCE(t.coping_strategy_attempted, 'None documented') AS attempted_coping_strategy,
    COALESCE(t.notes, 'N/A') AS clinical_notes
FROM patient_data.triggers_and_risk_factors t
WHERE t.patient_id = 'P-005'
ORDER BY 
    CASE t.impact_level 
        WHEN 'HIGH' THEN 1 
        WHEN 'MODERATE' THEN 2 
        WHEN 'LOW' THEN 3 
        ELSE 4 
    END,
    t.category ASC;


-- ----------------------------------------------------------------------------
-- Query 4: Previous Interventions, Adherence & Relapse Factors
-- Purpose: Analyzes past treatment attempts across patients (e.g. 'P-001', 'P-002', 'P-008')
--          to identify why standalone detox or rapid weaning failed without continued support.
-- ----------------------------------------------------------------------------
SELECT 
    i.patient_id,
    p.synthetic_name,
    p.primary_diagnosis,
    i.intervention_type,
    i.modality_or_medication,
    i.approx_start_date,
    i.duration_weeks,
    i.completion_status,
    i.reported_outcome,
    COALESCE(i.perceived_barriers_or_reasons_for_relapse, 'None noted') AS relapse_or_dropout_barriers
FROM patient_data.previous_interventions i
JOIN patient_data.patients p ON i.patient_id = p.id
WHERE i.patient_id IN ('P-001', 'P-002', 'P-008')
ORDER BY i.patient_id, i.approx_start_date ASC;


-- ----------------------------------------------------------------------------
-- Query 5: Pedagogical RAG Fact Extraction for DeepSeek LLM Context
-- Purpose: Formats the exact clinical fact block injected into student research prompts
--          for Batch 07 RAG synthesis.
-- ----------------------------------------------------------------------------
SELECT 
    patient_id,
    synthetic_name,
    primary_diagnosis,
    rag_context_text
FROM patient_data.patient_rag_context_v
WHERE patient_id = 'P-003';


-- ----------------------------------------------------------------------------
-- Query 6: Cross-Patient Pedagogical Comparison Matrix
-- Purpose: Demonstrates across all 10 cases that addiction category alone does NOT
--          determine treatment suitability; biopsychosocial factors (organ health,
--          social context, previous adherence, readiness stage) dictate individualized care.
-- ----------------------------------------------------------------------------
SELECT 
    p.id AS patient_id,
    p.synthetic_name,
    p.age,
    p.gender,
    p.primary_diagnosis,
    p.overall_severity,
    p.readiness_stage,
    sub.substance_or_behavior_type AS primary_substance,
    sub.route_of_administration,
    sub.physical_tolerance_reported,
    p.living_situation,
    COUNT(DISTINCT trig.id) AS total_triggers,
    COUNT(DISTINCT prev.id) AS past_interventions_count,
    MAX(obs.observation_date) AS latest_observation_date
FROM patient_data.patients p
LEFT JOIN patient_data.substance_or_behavior_use sub 
    ON p.id = sub.patient_id AND sub.is_primary = TRUE
LEFT JOIN patient_data.triggers_and_risk_factors trig 
    ON p.id = trig.patient_id
LEFT JOIN patient_data.previous_interventions prev 
    ON p.id = prev.patient_id
LEFT JOIN patient_data.progress_observations obs 
    ON p.id = obs.patient_id
GROUP BY 
    p.id, p.synthetic_name, p.age, p.gender, p.primary_diagnosis, 
    p.overall_severity, p.readiness_stage, sub.substance_or_behavior_type, 
    sub.route_of_administration, sub.physical_tolerance_reported, p.living_situation
ORDER BY p.id ASC;


-- ----------------------------------------------------------------------------
-- Query 7: Database Referential Integrity & Orphan Record Audit
-- Purpose: Acceptance test query to confirm zero broken foreign keys and full coverage.
-- ----------------------------------------------------------------------------
SELECT 
    'patient_history_events' AS table_name,
    COUNT(*) AS total_rows,
    COUNT(*) FILTER (WHERE p.id IS NULL) AS orphan_rows
FROM patient_data.patient_history_events e
LEFT JOIN patient_data.patients p ON e.patient_id = p.id

UNION ALL

SELECT 
    'substance_or_behavior_use' AS table_name,
    COUNT(*) AS total_rows,
    COUNT(*) FILTER (WHERE p.id IS NULL) AS orphan_rows
FROM patient_data.substance_or_behavior_use s
LEFT JOIN patient_data.patients p ON s.patient_id = p.id

UNION ALL

SELECT 
    'triggers_and_risk_factors' AS table_name,
    COUNT(*) AS total_rows,
    COUNT(*) FILTER (WHERE p.id IS NULL) AS orphan_rows
FROM patient_data.triggers_and_risk_factors t
LEFT JOIN patient_data.patients p ON t.patient_id = p.id

UNION ALL

SELECT 
    'previous_interventions' AS table_name,
    COUNT(*) AS total_rows,
    COUNT(*) FILTER (WHERE p.id IS NULL) AS orphan_rows
FROM patient_data.previous_interventions i
LEFT JOIN patient_data.patients p ON i.patient_id = p.id

UNION ALL

SELECT 
    'progress_observations' AS table_name,
    COUNT(*) AS total_rows,
    COUNT(*) FILTER (WHERE p.id IS NULL) AS orphan_rows
FROM patient_data.progress_observations o
LEFT JOIN patient_data.patients p ON o.patient_id = p.id;


-- ----------------------------------------------------------------------------
-- Query 8: Safety & Synthetic Flag Compliance Audit
-- Purpose: Verifies that 100% of patient records and child records are strictly labeled synthetic.
-- ----------------------------------------------------------------------------
SELECT 
    'patients' AS table_name,
    COUNT(*) AS total_records,
    COUNT(*) FILTER (WHERE is_synthetic = TRUE) AS synthetic_records,
    COUNT(*) FILTER (WHERE is_synthetic IS NOT TRUE) AS non_synthetic_violation_count
FROM patient_data.patients

UNION ALL

SELECT 
    'patient_history_events',
    COUNT(*),
    COUNT(*) FILTER (WHERE is_synthetic = TRUE),
    COUNT(*) FILTER (WHERE is_synthetic IS NOT TRUE)
FROM patient_data.patient_history_events

UNION ALL

SELECT 
    'substance_or_behavior_use',
    COUNT(*),
    COUNT(*) FILTER (WHERE is_synthetic = TRUE),
    COUNT(*) FILTER (WHERE is_synthetic IS NOT TRUE)
FROM patient_data.substance_or_behavior_use

UNION ALL

SELECT 
    'triggers_and_risk_factors',
    COUNT(*),
    COUNT(*) FILTER (WHERE is_synthetic = TRUE),
    COUNT(*) FILTER (WHERE is_synthetic IS NOT TRUE)
FROM patient_data.triggers_and_risk_factors

UNION ALL

SELECT 
    'previous_interventions',
    COUNT(*),
    COUNT(*) FILTER (WHERE is_synthetic = TRUE),
    COUNT(*) FILTER (WHERE is_synthetic IS NOT TRUE)
FROM patient_data.previous_interventions

UNION ALL

SELECT 
    'progress_observations',
    COUNT(*),
    COUNT(*) FILTER (WHERE is_synthetic = TRUE),
    COUNT(*) FILTER (WHERE is_synthetic IS NOT TRUE)
FROM patient_data.progress_observations;
