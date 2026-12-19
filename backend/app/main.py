"""
NeuroRecovery Lab - FastAPI Application (Batch 03)
Educational research assistant with semantic retrieval for psychology students studying addiction treatment.
"""

from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI, Request, status, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from backend.app.config import settings
from backend.app.database import engine, SessionLocal, Base, is_postgres_connected
from backend.app.seed_loader import ensure_seed_data
from backend.app.schemas.common import ErrorResponse, ErrorDetail
from backend.app.routers import (
    health_router,
    patients_router,
    papers_router,
    sessions_router,
    auth_router,
    retrieval_router,
    assistant_router,
    orchestration_router,
    audit_router,
)

# Configure logging
logging.basicConfig(level=getattr(logging, settings.LOG_LEVEL, logging.INFO))
logger = logging.getLogger("neurorecovery.api")


def init_db():
    """Initializes SQLite development tables and seeds synthetic records.

    PostgreSQL schemas are created through Alembic/SQL migrations so startup
    cannot create pgvector tables ahead of their extension and migration.
    """
    try:
        if not is_postgres_connected:
            Base.metadata.create_all(bind=engine)
        with SessionLocal() as db:
            ensure_seed_data(db)
        if is_postgres_connected:
            logger.info("PostgreSQL schema verified and synthetic seed data confirmed.")
        else:
            logger.info("SQLite development models verified and synthetic seed data confirmed.")
    except Exception as e:
        if is_postgres_connected:
            logger.exception("PostgreSQL database initialization failed; apply Alembic migrations before using the API.")
        else:
            logger.exception("Local SQLite database initialization failed.")


init_db()

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description=(
        "Educational research assistant API for psychology students studying addiction treatment.\n\n"
        "> **Important Notice:** This is an educational tool for training psychology students. "
        "It does not provide medical advice, diagnosis, or clinical prescriptions. "
        "All patient profiles (`P-001` through `P-010`) are synthetic teaching constructs."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# ----------------------------------------------------------------------------
# Narrow CORS Configuration for Local Development Frontend
# ----------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


# ----------------------------------------------------------------------------
# Standardized Error Handlers
# ----------------------------------------------------------------------------
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Formats HTTP exceptions into standard ErrorResponse structure."""
    if isinstance(exc.detail, dict) and "code" in exc.detail:
        error_payload = exc.detail
    else:
        error_payload = {
            "code": f"HTTP_{exc.status_code}",
            "message": str(exc.detail),
            "details": None,
        }
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": error_payload},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Formats Pydantic v2 request validation errors into standard ErrorResponse."""
    errors = []
    for err in exc.errors():
        field = " -> ".join(str(loc) for loc in err.get("loc", []))
        msg = err.get("msg", "Invalid value")
        errors.append(f"{field}: {msg}")

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Input validation failed. Please check request parameters or body.",
                "details": errors,
            }
        },
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    """Catches unhandled errors and returns consistent 500 error."""
    logger.error(f"Unhandled exception on {request.method} {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected error occurred processing your request.",
                "details": str(exc) if settings.APP_ENV == "development" else None,
            }
        },
    )


# ----------------------------------------------------------------------------
# Mount API Routers
# ----------------------------------------------------------------------------
app.include_router(health_router, prefix=settings.API_PREFIX)
app.include_router(auth_router, prefix=settings.API_PREFIX)
app.include_router(patients_router, prefix=settings.API_PREFIX)
app.include_router(papers_router, prefix=settings.API_PREFIX)
app.include_router(sessions_router, prefix=settings.API_PREFIX)
app.include_router(retrieval_router, prefix=settings.API_PREFIX)
app.include_router(assistant_router, prefix=settings.API_PREFIX)
app.include_router(orchestration_router, prefix=settings.API_PREFIX)
app.include_router(audit_router, prefix=settings.API_PREFIX)


@app.get("/", include_in_schema=False)
def root_redirect():
    """Root redirect message pointing to API documentation."""
    return {
        "project": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "docs_url": "/docs",
        "health_url": f"{settings.API_PREFIX}/health",
        "patients_url": f"{settings.API_PREFIX}/patients",
        "disclaimer": "All patient cases are synthetic. For educational research training only.",
    }
