"""
NeuroRecovery Lab - Pydantic Schemas Registry (Batch 03)
"""

from backend.app.schemas.common import (
    HealthResponse,
    ErrorDetail,
    ErrorResponse,
    PaginationMeta,
    PaginatedResponse,
)
from backend.app.schemas.patient import (
    PatientSummary,
    PatientHistoryEventSchema,
    SubstanceUseSchema,
    TriggerSchema,
    InterventionSchema,
    ProgressObservationSchema,
    PatientDossierResponse,
)
from backend.app.schemas.session import (
    SessionCreate,
    SessionResponse,
    MessageCreate,
    MessageResponse,
)
from backend.app.schemas.paper import ResearchPaperResponse
from backend.app.schemas.auth import UserResponse, AuthSessionInfo, LoginUrlResponse

__all__ = [
    "HealthResponse",
    "ErrorDetail",
    "ErrorResponse",
    "PaginationMeta",
    "PaginatedResponse",
    "PatientSummary",
    "PatientHistoryEventSchema",
    "SubstanceUseSchema",
    "TriggerSchema",
    "InterventionSchema",
    "ProgressObservationSchema",
    "PatientDossierResponse",
    "SessionCreate",
    "SessionResponse",
    "MessageCreate",
    "MessageResponse",
    "ResearchPaperResponse",
    "UserResponse",
    "AuthSessionInfo",
    "LoginUrlResponse",
]
