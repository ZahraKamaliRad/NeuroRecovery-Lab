"""Initial schema for patient_data, sessions, and papers

Revision ID: 001_initial_schema
Revises: 
Create Date: 2026-11-09 12:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '001_initial_schema'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Ensure patient_data schema exists in PostgreSQL
    op.execute("CREATE SCHEMA IF NOT EXISTS patient_data;")

    # 2. Patients table
    op.create_table(
        'patients',
        sa.Column('id', sa.String(length=10), nullable=False),
        sa.Column('synthetic_name', sa.String(length=100), nullable=False),
        sa.Column('age', sa.SmallInteger(), nullable=False),
        sa.Column('gender', sa.String(length=30), nullable=False),
        sa.Column('occupation', sa.String(length=150), nullable=False),
        sa.Column('primary_diagnosis', sa.String(length=150), nullable=False),
        sa.Column('overall_severity', sa.String(length=30), nullable=False),
        sa.Column('readiness_stage', sa.String(length=30), nullable=False),
        sa.Column('brief_history_summary', sa.Text(), nullable=False),
        sa.Column('synthetic_background', sa.Text(), nullable=False),
        sa.Column('social_context', sa.Text(), nullable=False),
        sa.Column('living_situation', sa.String(length=150), nullable=False),
        sa.Column('family_history_summary', sa.Text(), nullable=True),
        sa.Column('legal_or_employment_risk', sa.Text(), nullable=True),
        sa.Column('suggested_research_questions', sa.JSON(), nullable=False),
        sa.Column('is_synthetic', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('synthetic_disclaimer', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        schema='patient_data'
    )

    # 3. History events
    op.create_table(
        'patient_history_events',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('patient_id', sa.String(length=10), nullable=False),
        sa.Column('event_date', sa.Date(), nullable=False),
        sa.Column('patient_age_at_event', sa.SmallInteger(), nullable=False),
        sa.Column('event_type', sa.String(length=50), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('severity_level', sa.String(length=30), nullable=False),
        sa.Column('source_of_information', sa.String(length=50), nullable=False),
        sa.Column('is_synthetic', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=True),
        sa.ForeignKeyConstraint(['patient_id'], ['patient_data.patients.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        schema='patient_data'
    )

    # 4. Substance or behavior use
    op.create_table(
        'substance_or_behavior_use',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('patient_id', sa.String(length=10), nullable=False),
        sa.Column('substance_or_behavior_type', sa.String(length=80), nullable=False),
        sa.Column('is_primary', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('pattern_of_use', sa.Text(), nullable=False),
        sa.Column('frequency', sa.String(length=50), nullable=False),
        sa.Column('route_of_administration', sa.String(length=50), nullable=False),
        sa.Column('typical_daily_dose_or_duration', sa.String(length=150), nullable=False),
        sa.Column('age_of_onset', sa.SmallInteger(), nullable=False),
        sa.Column('years_of_regular_use', sa.Numeric(precision=4, scale=1), nullable=False),
        sa.Column('physical_tolerance_reported', sa.Boolean(), nullable=False),
        sa.Column('withdrawal_symptoms_description', sa.Text(), nullable=True),
        sa.Column('last_used_date', sa.Date(), nullable=True),
        sa.Column('is_synthetic', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=True),
        sa.ForeignKeyConstraint(['patient_id'], ['patient_data.patients.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        schema='patient_data'
    )

    # 5. Triggers and risk factors
    op.create_table(
        'triggers_and_risk_factors',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('patient_id', sa.String(length=10), nullable=False),
        sa.Column('category', sa.String(length=50), nullable=False),
        sa.Column('trigger_description', sa.Text(), nullable=False),
        sa.Column('impact_level', sa.String(length=30), nullable=False),
        sa.Column('is_modifiable', sa.Boolean(), nullable=False),
        sa.Column('coping_strategy_attempted', sa.Text(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('is_synthetic', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=True),
        sa.ForeignKeyConstraint(['patient_id'], ['patient_data.patients.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        schema='patient_data'
    )

    # 6. Previous interventions
    op.create_table(
        'previous_interventions',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('patient_id', sa.String(length=10), nullable=False),
        sa.Column('intervention_type', sa.String(length=60), nullable=False),
        sa.Column('modality_or_medication', sa.String(length=200), nullable=False),
        sa.Column('approx_start_date', sa.Date(), nullable=True),
        sa.Column('approx_end_date', sa.Date(), nullable=True),
        sa.Column('duration_weeks', sa.Numeric(precision=6, scale=1), nullable=True),
        sa.Column('completion_status', sa.String(length=50), nullable=False),
        sa.Column('reported_outcome', sa.Text(), nullable=False),
        sa.Column('perceived_barriers_or_reasons_for_relapse', sa.Text(), nullable=True),
        sa.Column('is_synthetic', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=True),
        sa.ForeignKeyConstraint(['patient_id'], ['patient_data.patients.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        schema='patient_data'
    )

    # 7. Progress observations
    op.create_table(
        'progress_observations',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('patient_id', sa.String(length=10), nullable=False),
        sa.Column('observation_date', sa.Date(), nullable=False),
        sa.Column('readiness_stage', sa.String(length=30), nullable=False),
        sa.Column('observed_behavioral_signs', sa.Text(), nullable=False),
        sa.Column('mental_status_exam_summary', sa.Text(), nullable=False),
        sa.Column('physical_exam_findings', sa.Text(), nullable=False),
        sa.Column('vital_signs', sa.JSON(), nullable=True),
        sa.Column('biomarkers_or_lab_findings', sa.JSON(), nullable=True),
        sa.Column('current_progress_notes', sa.Text(), nullable=False),
        sa.Column('immediate_goals', sa.Text(), nullable=False),
        sa.Column('pedagogical_discussion_points', sa.Text(), nullable=False),
        sa.Column('is_synthetic', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=True),
        sa.ForeignKeyConstraint(['patient_id'], ['patient_data.patients.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        schema='patient_data'
    )

    # 8. Consultation sessions & messages
    op.create_table(
        'consultation_sessions',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('patient_id', sa.String(length=10), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('mode', sa.String(length=30), nullable=False, server_default='rag'),
        sa.Column('owner_user_id', sa.String(length=100), nullable=False, server_default='dev-student-user'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )

    op.create_table(
        'session_messages',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('session_id', sa.String(length=36), nullable=False),
        sa.Column('role', sa.String(length=20), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('mode', sa.String(length=30), nullable=False, server_default='rag'),
        sa.Column('citation_ids', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=True),
        sa.ForeignKeyConstraint(['session_id'], ['consultation_sessions.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )

    # 9. Research Papers
    op.create_table(
        'research_papers',
        sa.Column('id', sa.String(length=50), nullable=False),
        sa.Column('title', sa.String(length=300), nullable=False),
        sa.Column('short_title', sa.String(length=100), nullable=False),
        sa.Column('authors', sa.String(length=200), nullable=False),
        sa.Column('publication_year', sa.Integer(), nullable=False),
        sa.Column('doi', sa.String(length=100), nullable=True),
        sa.Column('publisher', sa.String(length=150), nullable=False),
        sa.Column('summary', sa.Text(), nullable=False),
        sa.Column('topics', sa.String(length=300), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    op.drop_table('research_papers')
    op.drop_table('session_messages')
    op.drop_table('consultation_sessions')
    op.drop_table('progress_observations', schema='patient_data')
    op.drop_table('previous_interventions', schema='patient_data')
    op.drop_table('triggers_and_risk_factors', schema='patient_data')
    op.drop_table('substance_or_behavior_use', schema='patient_data')
    op.drop_table('patient_history_events', schema='patient_data')
    op.drop_table('patients', schema='patient_data')
    op.execute("DROP SCHEMA IF EXISTS patient_data RESTRICT;")
