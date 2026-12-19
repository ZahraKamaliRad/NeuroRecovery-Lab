-- ============================================================================
-- NeuroRecovery Lab - PostgreSQL Rollback Migration down_002
-- Description: Drop pedagogical views and indexes
-- ============================================================================

DROP VIEW IF EXISTS patient_data.patient_rag_context_v;
DROP VIEW IF EXISTS patient_data.patient_chronological_timeline_v;
DROP VIEW IF EXISTS patient_data.patient_profile_v;

DROP INDEX IF EXISTS patient_data.idx_progress_vitals_gin;
DROP INDEX IF EXISTS patient_data.idx_progress_biomarkers_gin;
DROP INDEX IF EXISTS patient_data.idx_patients_questions_gin;

DROP INDEX IF EXISTS patient_data.idx_interventions_type;
DROP INDEX IF EXISTS patient_data.idx_triggers_category;
DROP INDEX IF EXISTS patient_data.idx_substance_type;
DROP INDEX IF EXISTS patient_data.idx_patients_readiness;
DROP INDEX IF EXISTS patient_data.idx_patients_severity;

DROP INDEX IF EXISTS patient_data.idx_progress_date;
DROP INDEX IF EXISTS patient_data.idx_interventions_start_date;
DROP INDEX IF EXISTS patient_data.idx_events_date;

DROP INDEX IF EXISTS patient_data.idx_progress_patient_id;
DROP INDEX IF EXISTS patient_data.idx_interventions_patient_id;
DROP INDEX IF EXISTS patient_data.idx_triggers_patient_id;
DROP INDEX IF EXISTS patient_data.idx_substance_patient_id;
DROP INDEX IF EXISTS patient_data.idx_events_patient_id;
