"""
NeuroRecovery Lab - Patient SQLAlchemy Models (Batch 03)
Maps the patient_data schema tables from Batch 02 to SQLAlchemy 2.x ORM models.
"""

import uuid
from typing import List, Optional
from sqlalchemy import (
    Column, String, SmallInteger, Text, Boolean, Date,
    DateTime, Numeric, ForeignKey, JSON, func
)
from sqlalchemy.orm import relationship
from backend.app.database import Base, is_postgres_connected

# Schema name in PostgreSQL
SCHEMA = "patient_data" if is_postgres_connected else None
TABLE_ARGS = {"schema": SCHEMA} if SCHEMA else {}


class Patient(Base):
    __tablename__ = "patients"
    __table_args__ = TABLE_ARGS

    id = Column(String(10), primary_key=True)
    synthetic_name = Column(String(100), nullable=False)
    age = Column(SmallInteger, nullable=False)
    gender = Column(String(30), nullable=False)
    occupation = Column(String(150), nullable=False)
    primary_diagnosis = Column(String(150), nullable=False)
    overall_severity = Column(String(30), nullable=False)
    readiness_stage = Column(String(30), nullable=False)
    brief_history_summary = Column(Text, nullable=False)
    synthetic_background = Column(Text, nullable=False)
    social_context = Column(Text, nullable=False)
    living_situation = Column(String(150), nullable=False)
    family_history_summary = Column(Text, nullable=True)
    legal_or_employment_risk = Column(Text, nullable=True)
    suggested_research_questions = Column(JSON, nullable=False, default=list)
    is_synthetic = Column(Boolean, nullable=False, default=True)
    synthetic_disclaimer = Column(
        Text,
        nullable=False,
        default="SYNTHETIC RECORD: Created exclusively for addiction-treatment research education. Not a real patient, medical record, or clinical prescription."
    )
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relational Children
    history_events = relationship(
        "PatientHistoryEvent",
        back_populates="patient",
        cascade="all, delete-orphan",
        order_by="PatientHistoryEvent.event_date"
    )
    substances = relationship(
        "SubstanceOrBehaviorUse",
        back_populates="patient",
        cascade="all, delete-orphan"
    )
    triggers = relationship(
        "TriggerAndRiskFactor",
        back_populates="patient",
        cascade="all, delete-orphan"
    )
    interventions = relationship(
        "PreviousIntervention",
        back_populates="patient",
        cascade="all, delete-orphan",
        order_by="PreviousIntervention.approx_start_date"
    )
    observations = relationship(
        "ProgressObservation",
        back_populates="patient",
        cascade="all, delete-orphan",
        order_by="desc(ProgressObservation.observation_date)"
    )


class PatientHistoryEvent(Base):
    __tablename__ = "patient_history_events"
    __table_args__ = TABLE_ARGS

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    patient_id = Column(
        String(10),
        ForeignKey(f"{SCHEMA}.patients.id" if SCHEMA else "patients.id", ondelete="CASCADE"),
        nullable=False
    )
    event_date = Column(Date, nullable=False)
    patient_age_at_event = Column(SmallInteger, nullable=False)
    event_type = Column(String(50), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    severity_level = Column(String(30), nullable=False)
    source_of_information = Column(String(50), nullable=False)
    is_synthetic = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    patient = relationship("Patient", back_populates="history_events")


class SubstanceOrBehaviorUse(Base):
    __tablename__ = "substance_or_behavior_use"
    __table_args__ = TABLE_ARGS

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    patient_id = Column(
        String(10),
        ForeignKey(f"{SCHEMA}.patients.id" if SCHEMA else "patients.id", ondelete="CASCADE"),
        nullable=False
    )
    substance_or_behavior_type = Column(String(80), nullable=False)
    is_primary = Column(Boolean, nullable=False, default=False)
    pattern_of_use = Column(Text, nullable=False)
    frequency = Column(String(50), nullable=False)
    route_of_administration = Column(String(50), nullable=False)
    typical_daily_dose_or_duration = Column(String(150), nullable=False)
    age_of_onset = Column(SmallInteger, nullable=False)
    years_of_regular_use = Column(Numeric(4, 1), nullable=False)
    physical_tolerance_reported = Column(Boolean, nullable=False)
    withdrawal_symptoms_description = Column(Text, nullable=True)
    last_used_date = Column(Date, nullable=True)
    is_synthetic = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    patient = relationship("Patient", back_populates="substances")


class TriggerAndRiskFactor(Base):
    __tablename__ = "triggers_and_risk_factors"
    __table_args__ = TABLE_ARGS

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    patient_id = Column(
        String(10),
        ForeignKey(f"{SCHEMA}.patients.id" if SCHEMA else "patients.id", ondelete="CASCADE"),
        nullable=False
    )
    category = Column(String(50), nullable=False)
    trigger_description = Column(Text, nullable=False)
    impact_level = Column(String(30), nullable=False)
    is_modifiable = Column(Boolean, nullable=False)
    coping_strategy_attempted = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    is_synthetic = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    patient = relationship("Patient", back_populates="triggers")


class PreviousIntervention(Base):
    __tablename__ = "previous_interventions"
    __table_args__ = TABLE_ARGS

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    patient_id = Column(
        String(10),
        ForeignKey(f"{SCHEMA}.patients.id" if SCHEMA else "patients.id", ondelete="CASCADE"),
        nullable=False
    )
    intervention_type = Column(String(60), nullable=False)
    modality_or_medication = Column(String(200), nullable=False)
    approx_start_date = Column(Date, nullable=True)
    approx_end_date = Column(Date, nullable=True)
    duration_weeks = Column(Numeric(6, 1), nullable=True)
    completion_status = Column(String(50), nullable=False)
    reported_outcome = Column(Text, nullable=False)
    perceived_barriers_or_reasons_for_relapse = Column(Text, nullable=True)
    is_synthetic = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    patient = relationship("Patient", back_populates="interventions")


class ProgressObservation(Base):
    __tablename__ = "progress_observations"
    __table_args__ = TABLE_ARGS

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    patient_id = Column(
        String(10),
        ForeignKey(f"{SCHEMA}.patients.id" if SCHEMA else "patients.id", ondelete="CASCADE"),
        nullable=False
    )
    observation_date = Column(Date, nullable=False)
    readiness_stage = Column(String(30), nullable=False)
    observed_behavioral_signs = Column(Text, nullable=False)
    mental_status_exam_summary = Column(Text, nullable=False)
    physical_exam_findings = Column(Text, nullable=False)
    vital_signs = Column(JSON, nullable=True)
    biomarkers_or_lab_findings = Column(JSON, nullable=True)
    current_progress_notes = Column(Text, nullable=False)
    immediate_goals = Column(Text, nullable=False)
    pedagogical_discussion_points = Column(Text, nullable=False)
    is_synthetic = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    patient = relationship("Patient", back_populates="observations")
