"""Authenticated, owner-scoped audit timeline and opt-in Gmail report endpoints."""

from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from fastapi.responses import RedirectResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.auth_deps import get_current_user
from backend.app.config import settings
from backend.app.database import get_db
from backend.app.models.audit import AuditEvent
from backend.app.models.user import User
from backend.app.schemas.audit import (
    AuditEventListResponse,
    AuditFeedbackRequest,
    GmailReportDeliveryResponse,
    GmailReportStatusResponse,
)
from backend.app.services.audit_service import get_session_events, record_event, require_owned_session
from backend.app.services.auth_service import (
    exchange_code_for_tokens,
    generate_oauth_state,
    get_google_authorization_url,
    verify_oauth_state,
)
from backend.app.services.gmail_reporting_service import (
    GMAIL_SEND_SCOPE,
    GmailReportingError,
    gmail_is_configured,
    has_enabled_consent,
    revoke_gmail_consent,
    save_gmail_consent,
    send_activity_summary,
)


router = APIRouter(prefix="/audit", tags=["Audit and Activity"])


@router.get("/sessions/{session_id}/events", response_model=AuditEventListResponse)
def get_audit_events(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    limit: Annotated[int, Query(ge=1, le=250)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return get_session_events(db, session_id=session_id, user_id=current_user.id, limit=limit, offset=offset)


@router.post("/sessions/{session_id}/feedback", status_code=status.HTTP_201_CREATED)
def submit_feedback(
    session_id: str,
    payload: AuditFeedbackRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_owned_session(db, session_id=session_id, user_id=current_user.id)
    event = record_event(
        db,
        event_type="student_feedback",
        user_id=current_user.id,
        session_id=session_id,
        correlation_id=payload.correlation_id,
        metadata={"rating": payload.rating, "helpful": payload.helpful, "category": payload.category},
    )
    return {"event_id": event.event_id, "status": "recorded"}


@router.get("/email/status", response_model=GmailReportStatusResponse)
def gmail_report_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    configured = gmail_is_configured()
    consented = has_enabled_consent(db, user_id=current_user.id) if configured else False
    message = None if configured else "Optional Gmail reporting is not configured by the administrator."
    if configured and not consented:
        message = "Email reports are off. Enable them only if you want to grant Gmail send access."
    return GmailReportStatusResponse(
        feature_enabled=configured,
        consented=consented,
        scope=GMAIL_SEND_SCOPE if configured else "",
        message=message,
    )


@router.get("/email/authorize", include_in_schema=False)
def authorize_gmail_reports(
    response: Response,
    current_user: User = Depends(get_current_user),
):
    if not gmail_is_configured():
        raise HTTPException(status_code=503, detail={"code": "GMAIL_REPORTING_DISABLED", "message": "Gmail reporting is not configured."})
    state = generate_oauth_state()
    url = get_google_authorization_url(state, scopes=GMAIL_SEND_SCOPE, redirect_uri=settings.GMAIL_REDIRECT_URI)
    redirect = RedirectResponse(url, status_code=302)
    redirect.set_cookie(
        key=settings.GMAIL_OAUTH_STATE_COOKIE_NAME,
        value=state,
        httponly=True,
        samesite="lax",
        secure=settings.APP_ENV != "development",
        max_age=900,
        path="/api/audit/email",
    )
    return redirect


@router.get("/email/callback", include_in_schema=False)
async def gmail_consent_callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cookie_state = request.cookies.get(settings.GMAIL_OAUTH_STATE_COOKIE_NAME)
    if not verify_oauth_state(state or "", cookie_state):
        raise HTTPException(status_code=400, detail={"code": "GMAIL_OAUTH_STATE_INVALID", "message": "Restart Gmail report authorization."})
    redirect_url = f"{settings.FRONTEND_URL}?gmail_reports="
    if error or not code:
        record_event(db, event_type="gmail_consent", user_id=current_user.id, metadata={"status": "cancelled", "scope": GMAIL_SEND_SCOPE})
        redirect = RedirectResponse(redirect_url + "cancelled", status_code=302)
    else:
        try:
            tokens = await exchange_code_for_tokens(code, redirect_uri=settings.GMAIL_REDIRECT_URI)
            save_gmail_consent(db, user_id=current_user.id, token_response=tokens)
            record_event(db, event_type="gmail_consent", user_id=current_user.id, metadata={"status": "granted", "scope": GMAIL_SEND_SCOPE})
            redirect = RedirectResponse(redirect_url + "enabled", status_code=302)
        except Exception:
            record_event(db, event_type="gmail_consent", user_id=current_user.id, metadata={"status": "failed", "scope": GMAIL_SEND_SCOPE})
            redirect = RedirectResponse(redirect_url + "failed", status_code=302)
    redirect.delete_cookie(settings.GMAIL_OAUTH_STATE_COOKIE_NAME, path="/api/audit/email")
    return redirect


@router.post("/email/disable")
def disable_gmail_reports(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    revoke_status = revoke_gmail_consent(db, user_id=current_user.id)
    record_event(
        db,
        event_type="gmail_consent",
        user_id=current_user.id,
        metadata={"status": "withdrawn" if revoke_status != "remote_revoke_failed" else "withdrawn_local_revoke_failed", "scope": GMAIL_SEND_SCOPE},
    )
    return {"consented": False, "revocation_status": revoke_status}


@router.post("/sessions/{session_id}/email-report", response_model=GmailReportDeliveryResponse)
def email_activity_report(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_owned_session(db, session_id=session_id, user_id=current_user.id)
    attempt = record_event(
        db,
        event_type="email_report_attempt",
        user_id=current_user.id,
        session_id=session_id,
        metadata={"status": "started", "window_hours": 24},
    )
    if not gmail_is_configured() or not has_enabled_consent(db, user_id=current_user.id):
        record_event(db, event_type="email_report_delivery", user_id=current_user.id, session_id=session_id, metadata={"status": "blocked", "provider": "gmail", "attempts": 0})
        return GmailReportDeliveryResponse(status="blocked", message="Enable Gmail reports with your consent before sending.", event_id=attempt.event_id)

    since = datetime.now(timezone.utc) - timedelta(hours=1)
    recent_attempts = db.scalar(
        select(func.count()).select_from(AuditEvent).where(
            AuditEvent.user_id == current_user.id,
            AuditEvent.event_type == "email_report_attempt",
            AuditEvent.timestamp >= since,
        )
    ) or 0
    if recent_attempts > settings.GMAIL_MAX_REPORTS_PER_HOUR:
        record_event(db, event_type="email_report_delivery", user_id=current_user.id, session_id=session_id, metadata={"status": "rate_limited", "provider": "gmail", "http_status": 429, "attempts": 0})
        raise HTTPException(status_code=429, detail={"code": "EMAIL_REPORT_RATE_LIMIT", "message": "Too many email reports were requested. Try again later."})

    rows = db.scalars(
        select(AuditEvent)
        .where(
            AuditEvent.user_id == current_user.id,
            AuditEvent.session_id == session_id,
            AuditEvent.timestamp >= datetime.now(timezone.utc) - timedelta(hours=24),
        )
        .order_by(AuditEvent.timestamp.desc())
        .limit(1000)
    ).all()
    questions = sum(row.event_type == "question_submitted" for row in rows)
    retrievals = sum(row.event_type == "retrieval_execution" and (row.event_metadata or {}).get("status") == "completed" for row in rows)
    completed = [row for row in rows if row.event_type == "workflow_completed" and (row.event_metadata or {}).get("status") == "complete"]
    errors = sum(row.event_type in ("workflow_node", "llm_response", "retrieval_execution") and (row.event_metadata or {}).get("status") in ("failed", "error") for row in rows)
    latencies = [float((row.event_metadata or {}).get("latency_ms")) for row in completed if (row.event_metadata or {}).get("latency_ms") is not None]
    summary = {
        "questions": questions,
        "retrievals": retrievals,
        "completed": len(completed),
        "errors": errors,
        "average_latency_ms": round(sum(latencies) / len(latencies)) if latencies else 0,
    }
    try:
        http_status, attempts = send_activity_summary(
            db,
            user_id=current_user.id,
            recipient=current_user.email,
            summary=summary,
        )
    except GmailReportingError as exc:
        record_event(
            db,
            event_type="email_report_delivery",
            user_id=current_user.id,
            session_id=session_id,
            metadata={"status": "failed", "provider": "gmail", "http_status": exc.status_code, "attempts": 0, "summary_counts": summary},
        )
        if exc.consent_revoked:
            record_event(db, event_type="gmail_consent", user_id=current_user.id, metadata={"status": "revoked", "scope": GMAIL_SEND_SCOPE})
        return GmailReportDeliveryResponse(status="failed", message=str(exc), event_id=attempt.event_id)
    delivery = record_event(
        db,
        event_type="email_report_delivery",
        user_id=current_user.id,
        session_id=session_id,
        metadata={"status": "sent", "provider": "gmail", "http_status": http_status, "attempts": attempts, "summary_counts": summary},
    )
    return GmailReportDeliveryResponse(status="sent", message="The minimal activity summary was sent to your signed-in Google account.", event_id=delivery.event_id)
