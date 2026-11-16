"""Write-once structured audit events and owner-scoped session access."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.models.audit import AuditEvent
from backend.app.models.session import ConsultationSession
from backend.app.schemas.audit import AuditEventListResponse, AuditEventResponse


EVENT_METADATA_KEYS: dict[str, set[str]] = {
    "sign_in": {"auth_method"},
    "sign_out": {"auth_method"},
    "session_created": {"mode", "patient_id", "case_selected"},
    "patient_case_selected": {"patient_id", "selection_source"},
    "question_submitted": {"question_length", "mode", "top_k", "topics", "patient_selected"},
    "workflow_node": {"node", "status", "latency_ms", "reason", "error_code"},
    "retrieval_execution": {
        "status", "model_name", "model_version", "embedding_dimension", "top_k", "topics",
        "selected_chunk_ids", "result_count", "latency_ms", "error_code",
    },
    "llm_request": {"provider", "model", "timeout_seconds", "max_tokens"},
    "llm_response": {"status", "http_status", "latency_ms", "error_code", "response_schema_valid"},
    "citation_validation": {"status", "accepted_count", "rejected_count", "conflict_count"},
    "workflow_completed": {"status", "latency_ms", "retrieval_used", "model", "source_mode"},
    "student_feedback": {"rating", "helpful", "category"},
    "email_report_attempt": {"status", "window_hours"},
    "email_report_delivery": {"status", "provider", "http_status", "attempts", "summary_counts"},
    "gmail_consent": {"status", "scope"},
}


def _safe_value(value: Any, *, depth: int = 0) -> Any:
    if depth > 3:
        return None
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, str):
        return value[:500]
    if isinstance(value, (list, tuple)):
        return [_safe_value(item, depth=depth + 1) for item in value[:100]]
    if isinstance(value, dict):
        return {
            str(key)[:80]: _safe_value(item, depth=depth + 1)
            for key, item in list(value.items())[:50]
        }
    return str(value)[:500]


def sanitize_event_metadata(event_type: str, metadata: dict[str, Any] | None) -> dict[str, Any]:
    """Allow only event-specific metadata keys; prompts, queries, content and tokens cannot be persisted."""
    allowed = EVENT_METADATA_KEYS.get(event_type, set())
    source = metadata or {}
    result = {key: _safe_value(value) for key, value in source.items() if key in allowed}
    # Keep selected identifiers bounded and never accept free-form prose here.
    if "selected_chunk_ids" in result:
        result["selected_chunk_ids"] = [str(item)[:80] for item in result["selected_chunk_ids"][:100]]
    if "topics" in result:
        result["topics"] = [str(item)[:80] for item in result["topics"][:12]]
    return result


def record_event(
    db: Session,
    *,
    event_type: str,
    user_id: str | None = None,
    session_id: str | None = None,
    correlation_id: str | None = None,
    metadata: dict[str, Any] | None = None,
    commit: bool = True,
) -> AuditEvent:
    event = AuditEvent(
        event_id=str(uuid.uuid4()),
        user_id=user_id,
        session_id=session_id,
        correlation_id=correlation_id,
        event_type=event_type,
        event_metadata=sanitize_event_metadata(event_type, metadata),
    )
    db.add(event)
    if commit:
        db.commit()
        db.refresh(event)
    else:
        db.flush()
    return event


def require_owned_session(db: Session, *, session_id: str, user_id: str) -> ConsultationSession:
    session = db.scalar(select(ConsultationSession).where(ConsultationSession.id == session_id))
    # Return the same response for missing and foreign sessions to avoid disclosing their existence.
    if not session or session.owner_user_id != user_id:
        raise HTTPException(status_code=404, detail={"code": "SESSION_NOT_FOUND", "message": "Session not found."})
    return session


def get_session_events(
    db: Session,
    *,
    session_id: str,
    user_id: str,
    limit: int = 100,
    offset: int = 0,
) -> AuditEventListResponse:
    require_owned_session(db, session_id=session_id, user_id=user_id)
    base = select(AuditEvent).where(
        AuditEvent.session_id == session_id,
        AuditEvent.user_id == user_id,
    )
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(
        base.order_by(AuditEvent.timestamp.asc(), AuditEvent.event_id.asc()).offset(offset).limit(limit)
    ).all()
    return AuditEventListResponse(
        session_id=session_id,
        total=total,
        limit=limit,
        offset=offset,
        events=[
            AuditEventResponse(
                event_id=row.event_id,
                timestamp=row.timestamp,
                user_id=row.user_id,
                session_id=row.session_id,
                correlation_id=row.correlation_id,
                event_type=row.event_type,
                metadata=row.event_metadata or {},
            )
            for row in rows
        ],
    )
