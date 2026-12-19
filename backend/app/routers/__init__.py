"""
NeuroRecovery Lab - API Routers Registry (Batch 03)
"""

from backend.app.routers.health import router as health_router
from backend.app.routers.patients import router as patients_router
from backend.app.routers.papers import router as papers_router
from backend.app.routers.sessions import router as sessions_router
from backend.app.routers.auth import router as auth_router
from backend.app.routers.retrieval import router as retrieval_router
from backend.app.routers.assistant import router as assistant_router
from backend.app.routers.orchestration import router as orchestration_router
from backend.app.routers.audit import router as audit_router

__all__ = [
    "health_router",
    "patients_router",
    "papers_router",
    "sessions_router",
    "auth_router",
    "retrieval_router",
    "assistant_router",
    "orchestration_router",
    "audit_router",
]
