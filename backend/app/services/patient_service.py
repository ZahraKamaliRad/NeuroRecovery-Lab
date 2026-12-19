"""
NeuroRecovery Lab - Patient Business Logic & Database Queries (Batch 03)
"""

from typing import List, Tuple, Optional
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import select, func, or_
from fastapi import HTTPException, status
from backend.app.models.patient import (
    Patient,
    PatientHistoryEvent,
    SubstanceOrBehaviorUse,
    TriggerAndRiskFactor,
    PreviousIntervention,
    ProgressObservation,
)
from backend.app.schemas.patient import (
    PatientSummary,
    PatientDossierResponse,
    PatientHistoryEventSchema,
    ProgressObservationSchema,
)


def get_patients(
    db: Session,
    limit: int = 10,
    offset: int = 0,
    search: Optional[str] = None,
    category: Optional[str] = None,
) -> Tuple[List[PatientSummary], int]:
    """
    Retrieves paginated synthetic patient summary cards with optional search and category filters.
    """
    stmt = select(Patient)

    if isinstance(search, str) and search.strip():
        search_term = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Patient.id.ilike(search_term),
                Patient.synthetic_name.ilike(search_term),
                Patient.primary_diagnosis.ilike(search_term),
                Patient.occupation.ilike(search_term),
            )
        )

    if isinstance(category, str) and category.strip() and category.strip().lower() != "all":
        cat_term = f"%{category.strip()}%"
        stmt = stmt.where(Patient.primary_diagnosis.ilike(cat_term))

    # Calculate total matching count
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = db.scalar(count_stmt) or 0

    # Order by stable synthetic ID
    stmt = stmt.order_by(Patient.id.asc()).offset(offset).limit(limit)
    patients = db.scalars(stmt).all()

    items = [PatientSummary.model_validate(p) for p in patients]
    return items, total


def get_patient_dossier(db: Session, patient_id: str) -> PatientDossierResponse:
    """
    Retrieves the complete clinical dossier for a given patient, including substances,
    triggers, previous interventions, and latest progress observation.
    """
    stmt = (
        select(Patient)
        .options(
            selectinload(Patient.substances),
            selectinload(Patient.triggers),
            selectinload(Patient.interventions),
            selectinload(Patient.observations),
        )
        .where(Patient.id == patient_id)
    )
    patient = db.scalar(stmt)
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "PATIENT_NOT_FOUND",
                "message": f"Synthetic patient case '{patient_id}' not found.",
                "details": f"Valid synthetic patient IDs are P-001 through P-010."
            }
        )

    latest_obs = patient.observations[0] if patient.observations else None
    latest_obs_schema = ProgressObservationSchema.model_validate(latest_obs) if latest_obs else None

    # Construct complete dossier response
    dossier = PatientDossierResponse(
        id=patient.id,
        synthetic_name=patient.synthetic_name,
        age=patient.age,
        gender=patient.gender,
        occupation=patient.occupation,
        primary_diagnosis=patient.primary_diagnosis,
        overall_severity=patient.overall_severity,
        readiness_stage=patient.readiness_stage,
        brief_history_summary=patient.brief_history_summary,
        synthetic_background=patient.synthetic_background,
        social_context=patient.social_context,
        living_situation=patient.living_situation,
        family_history_summary=patient.family_history_summary,
        legal_or_employment_risk=patient.legal_or_employment_risk,
        suggested_research_questions=patient.suggested_research_questions,
        is_synthetic=patient.is_synthetic,
        synthetic_disclaimer=patient.synthetic_disclaimer,
        substances=patient.substances,
        triggers=patient.triggers,
        interventions=patient.interventions,
        latest_observation=latest_obs_schema,
    )
    return dossier


def get_patient_history(db: Session, patient_id: str) -> List[PatientHistoryEventSchema]:
    """
    Retrieves the chronological history trajectory for a patient.
    """
    # Check patient existence
    patient_exists = db.scalar(select(func.count(Patient.id)).where(Patient.id == patient_id))
    if not patient_exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "PATIENT_NOT_FOUND",
                "message": f"Synthetic patient case '{patient_id}' not found.",
                "details": f"Valid synthetic patient IDs are P-001 through P-010."
            }
        )

    stmt = (
        select(PatientHistoryEvent)
        .where(PatientHistoryEvent.patient_id == patient_id)
        .order_by(PatientHistoryEvent.event_date.asc())
    )
    events = db.scalars(stmt).all()
    return [PatientHistoryEventSchema.model_validate(ev) for ev in events]
