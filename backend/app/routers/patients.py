"""
NeuroRecovery Lab - Patients Router (Batch 03)
Exposes endpoints for synthetic patient discovery, detailed case dossiers, and chronological timelines.
"""

from typing import Annotated, List, Optional
from fastapi import APIRouter, Depends, Query, Path, status
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.schemas.common import PaginatedResponse, PaginationMeta, ErrorResponse
from backend.app.schemas.patient import (
    PatientSummary,
    PatientDossierResponse,
    PatientHistoryEventSchema,
)
from backend.app.services.patient_service import (
    get_patients,
    get_patient_dossier,
    get_patient_history,
)

router = APIRouter(prefix="/patients", tags=["Patients"])


@router.get(
    "",
    response_model=PaginatedResponse[PatientSummary],
    summary="List Synthetic Patients",
    description="Returns a paginated list of synthetic adult addiction patient profiles (P-001 through P-010) with optional search and category filters."
)
def list_patients(
    limit: Annotated[int, Query(ge=1, le=100, description="Maximum patients per page")] = 10,
    offset: Annotated[int, Query(ge=0, description="Items to skip for pagination")] = 0,
    search: Annotated[Optional[str], Query(description="Search by name, ID, diagnosis, or occupation")] = None,
    category: Annotated[Optional[str], Query(description="Filter by addiction category (e.g. Alcohol, Opioid, Stimulant, Cannabis, Gambling, Gaming)")] = None,
    db: Session = Depends(get_db),
):
    items, total = get_patients(db, limit=limit, offset=offset, search=search, category=category)
    return PaginatedResponse(
        items=items,
        meta=PaginationMeta(
            total=total,
            limit=limit,
            offset=offset,
            has_more=(offset + len(items)) < total,
        )
    )


@router.get(
    "/{patient_id}",
    response_model=PatientDossierResponse,
    responses={
        404: {"model": ErrorResponse, "description": "Patient not found"},
        422: {"model": ErrorResponse, "description": "Invalid Patient ID format"},
    },
    summary="Get Patient Case Dossier",
    description="Retrieves the comprehensive structured case dossier for a specific synthetic patient, including substance patterns, triggers, previous interventions, and latest observation."
)
def get_patient(
    patient_id: str = Path(
        ...,
        description="Synthetic patient identifier (P-001 to P-010)",
        pattern=r"^P-[0-9]{3}$",
        examples=["P-001", "P-002"]
    ),
    db: Session = Depends(get_db),
):
    return get_patient_dossier(db, patient_id=patient_id)


@router.get(
    "/{patient_id}/history",
    response_model=List[PatientHistoryEventSchema],
    responses={
        404: {"model": ErrorResponse, "description": "Patient not found"},
        422: {"model": ErrorResponse, "description": "Invalid Patient ID format"},
    },
    summary="Get Patient Chronological History",
    description="Retrieves the chronological milestone events and trajectory for a synthetic patient ordered from onset to baseline evaluation."
)
def get_history(
    patient_id: str = Path(
        ...,
        description="Synthetic patient identifier (P-001 to P-010)",
        pattern=r"^P-[0-9]{3}$",
        examples=["P-001", "P-002"]
    ),
    db: Session = Depends(get_db),
):
    return get_patient_history(db, patient_id=patient_id)
