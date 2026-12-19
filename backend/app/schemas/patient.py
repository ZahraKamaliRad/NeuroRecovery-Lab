"""
NeuroRecovery Lab - Patient Pydantic v2 Schemas (Batch 03)
Structured request and response models for patients, dossiers, and timelines.
"""

from datetime import date, datetime
from typing import List, Optional, Any, Dict
from pydantic import BaseModel, Field, ConfigDict


class PatientSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str = Field(description="Stable synthetic patient ID (e.g. P-001)", pattern=r"^P-[0-9]{3}$")
    name: str = Field(description="Synthetic patient name with initials", alias="synthetic_name")
    age: int = Field(ge=18, le=100, description="Patient age")
    gender: str = Field(description="Gender identity")
    occupation: str = Field(description="Occupation")
    primary_diagnosis: str = Field(description="Primary clinical diagnosis")
    overall_severity: str = Field(description="Clinical severity tier (MILD, MODERATE, SEVERE, CRITICAL)")
    readiness_stage: str = Field(description="Transtheoretical Model stage of change")
    brief_history: str = Field(description="Summary of addiction history", alias="brief_history_summary")
    is_synthetic: bool = Field(default=True, description="Strict synthetic data label")
    synthetic_disclaimer: str = Field(description="Educational synthetic disclaimer")


class PatientHistoryEventSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    event_date: date
    patient_age_at_event: int
    event_type: str
    title: str
    description: str
    severity_level: str
    source_of_information: str
    is_synthetic: bool = True


class SubstanceUseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    substance_or_behavior_type: str
    is_primary: bool
    pattern_of_use: str
    frequency: str
    route_of_administration: str
    typical_daily_dose_or_duration: str
    age_of_onset: int
    years_of_regular_use: float
    physical_tolerance_reported: bool
    withdrawal_symptoms_description: Optional[str] = None
    last_used_date: Optional[date] = None


class TriggerSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    category: str
    trigger_description: str
    impact_level: str
    is_modifiable: bool
    coping_strategy_attempted: Optional[str] = None
    notes: Optional[str] = None


class InterventionSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    intervention_type: str
    modality_or_medication: str
    approx_start_date: Optional[date] = None
    approx_end_date: Optional[date] = None
    duration_weeks: Optional[float] = None
    completion_status: str
    reported_outcome: str
    perceived_barriers_or_reasons_for_relapse: Optional[str] = None


class ProgressObservationSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    observation_date: date
    readiness_stage: str
    observed_behavioral_signs: str
    mental_status_exam_summary: str
    physical_exam_findings: str
    vital_signs: Optional[Dict[str, Any]] = None
    biomarkers_or_lab_findings: Optional[Dict[str, Any]] = None
    current_progress_notes: str
    immediate_goals: str
    pedagogical_discussion_points: str


class PatientDossierResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str = Field(pattern=r"^P-[0-9]{3}$")
    name: str = Field(alias="synthetic_name")
    age: int
    gender: str
    occupation: str
    primary_diagnosis: str
    overall_severity: str
    readiness_stage: str
    brief_history: str = Field(alias="brief_history_summary")
    synthetic_background: str
    social_context: str
    living_situation: str
    family_history: Optional[str] = Field(default=None, alias="family_history_summary")
    legal_or_employment_risk: Optional[str] = None
    suggested_questions: List[str] = Field(default_factory=list, alias="suggested_research_questions")
    is_synthetic: bool = True
    synthetic_disclaimer: str

    # Normalized Nested Collections
    substances: List[SubstanceUseSchema] = Field(default_factory=list)
    triggers: List[TriggerSchema] = Field(default_factory=list)
    previous_interventions: List[InterventionSchema] = Field(default_factory=list, alias="interventions")
    latest_observation: Optional[ProgressObservationSchema] = None
