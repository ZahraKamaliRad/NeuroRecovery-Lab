-- ============================================================================
-- NeuroRecovery Lab - PostgreSQL Rollback Migration down_001
-- Description: Drop patient_data normalized tables and schema
-- ============================================================================

DROP TABLE IF EXISTS patient_data.progress_observations CASCADE;
DROP TABLE IF EXISTS patient_data.previous_interventions CASCADE;
DROP TABLE IF EXISTS patient_data.triggers_and_risk_factors CASCADE;
DROP TABLE IF EXISTS patient_data.substance_or_behavior_use CASCADE;
DROP TABLE IF EXISTS patient_data.patient_history_events CASCADE;
DROP TABLE IF EXISTS patient_data.patients CASCADE;

-- Optionally drop the schema if empty
DROP SCHEMA IF EXISTS patient_data RESTRICT;
