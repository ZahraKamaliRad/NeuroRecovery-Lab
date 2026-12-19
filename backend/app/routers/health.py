"""
NeuroRecovery Lab - Health Router (Batch 03)
"""

from fastapi import APIRouter
from backend.app.schemas.common import HealthResponse
from backend.app.database import check_db_connection, engine, SessionLocal
from backend.app.config import settings
from backend.app.models.retrieval import ResearchChunk, RetrievalEmbeddingProfile
from sqlalchemy import func, select

router = APIRouter(prefix="", tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="API Health Status",
    description="Returns API service health, version, environment, and live database connectivity."
)
def get_health() -> HealthResponse:
    db_ok = check_db_connection()
    corpus_ready = False
    if db_ok and engine.dialect.name == "postgresql":
        try:
            with SessionLocal() as db:
                profile = db.get(RetrievalEmbeddingProfile, 1)
                count = db.scalar(select(func.count()).select_from(ResearchChunk)) or 0
                corpus_ready = profile is not None and count > 0
        except Exception:
            # Health output is safe for clients; diagnostics are logged server-side.
            import logging
            logging.getLogger("neurorecovery.health").exception("Could not inspect retrieval corpus readiness")
    return HealthResponse(
        status="ok" if db_ok else "degraded",
        database_connected=db_ok,
        version=settings.VERSION,
        app_env=settings.APP_ENV,
        database_backend=engine.dialect.name,
        retrieval_corpus_ready=corpus_ready,
        deepseek_configured=all((settings.DEEPSEEK_API_KEY.strip(), settings.DEEPSEEK_ENDPOINT.strip(), settings.DEEPSEEK_MODEL.strip())),
        google_oauth_configured=bool(settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET),
        gmail_reporting_configured=bool(settings.GMAIL_REPORTING_ENABLED and settings.GMAIL_TOKEN_ENCRYPTION_KEY),
    )
