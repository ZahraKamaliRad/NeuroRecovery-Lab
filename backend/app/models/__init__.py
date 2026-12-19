"""
NeuroRecovery Lab - SQLAlchemy Models Registry (Batch 03)
"""

from backend.app.models.patient import (
    Patient,
    PatientHistoryEvent,
    SubstanceOrBehaviorUse,
    TriggerAndRiskFactor,
    PreviousIntervention,
    ProgressObservation,
)
from backend.app.models.session import ConsultationSession, SessionMessage
from backend.app.models.paper import ResearchPaper
from backend.app.models.user import User, UserSession
from backend.app.models.audit import AuditEvent, GmailReportConsent
from backend.app.models.retrieval import (
    RetrievalEmbeddingProfile,
    RetrievalIngestionRun,
    ResearchChunk,
    ResearchChunkTopic,
)

__all__ = [
    "Patient",
    "PatientHistoryEvent",
    "SubstanceOrBehaviorUse",
    "TriggerAndRiskFactor",
    "PreviousIntervention",
    "ProgressObservation",
    "ConsultationSession",
    "SessionMessage",
    "ResearchPaper",
    "User",
    "UserSession",
    "AuditEvent",
    "GmailReportConsent",
    "RetrievalEmbeddingProfile",
    "RetrievalIngestionRun",
    "ResearchChunk",
    "ResearchChunkTopic",
]
