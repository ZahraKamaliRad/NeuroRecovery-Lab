"""
NeuroRecovery Lab - Session Service & Ownership Enforcement (Batch 04)
Enforces multi-tenant ownership: students and researchers can only access,
list, inspect, and modify their own consultation sessions.
"""

from typing import List, Tuple
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import select, func
from fastapi import HTTPException, status
from backend.app.models.session import ConsultationSession, SessionMessage
from backend.app.models.patient import Patient
from backend.app.schemas.session import SessionCreate, SessionResponse, MessageCreate, MessageResponse
from backend.app.services.audit_service import record_event


def list_sessions(
    db: Session,
    owner_user_id: str,
    limit: int = 20,
    offset: int = 0
) -> Tuple[List[SessionResponse], int]:
    """
    Lists consultation sessions owned by the authenticated user.
    Enforces strict user isolation.
    """
    base_query = select(ConsultationSession).where(ConsultationSession.owner_user_id == owner_user_id)

    count_stmt = select(func.count()).select_from(base_query.subquery())
    total = db.scalar(count_stmt) or 0

    stmt = (
        base_query
        .options(selectinload(ConsultationSession.messages))
        .order_by(ConsultationSession.updated_at.desc())
        .offset(offset)
        .limit(limit)
    )
    sessions = db.scalars(stmt).all()

    items = []
    for s in sessions:
        items.append(SessionResponse(
            id=s.id,
            patient_id=s.patient_id,
            title=s.title,
            mode=s.mode,
            owner_user_id=s.owner_user_id,
            created_at=s.created_at,
            updated_at=s.updated_at,
            message_count=len(s.messages),
        ))
    return items, total


def create_session(
    db: Session,
    session_in: SessionCreate,
    owner_user_id: str
) -> SessionResponse:
    """
    Creates a new consultation session linked to a synthetic patient case
    and owned by the authenticated user.
    """
    # General research-only sessions may omit a selected synthetic case.
    patient = db.scalar(select(Patient).where(Patient.id == session_in.patient_id)) if session_in.patient_id else None
    if session_in.patient_id and not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "PATIENT_NOT_FOUND",
                "message": f"Cannot create session for non-existent patient '{session_in.patient_id}'.",
                "details": "Patient ID must be between P-001 and P-010."
            }
        )

    title = session_in.title or (
        f"Consultation: {patient.id} - {patient.synthetic_name}" if patient else "General research session"
    )
    new_session = ConsultationSession(
        patient_id=session_in.patient_id,
        title=title,
        mode=session_in.mode,
        owner_user_id=owner_user_id
    )
    db.add(new_session)
    db.commit()
    db.refresh(new_session)
    record_event(
        db,
        event_type="session_created",
        user_id=owner_user_id,
        session_id=new_session.id,
        metadata={"mode": new_session.mode, "patient_id": new_session.patient_id, "case_selected": bool(new_session.patient_id)},
    )
    if new_session.patient_id:
        record_event(
            db,
            event_type="patient_case_selected",
            user_id=owner_user_id,
            session_id=new_session.id,
            metadata={"patient_id": new_session.patient_id, "selection_source": "session_creation"},
        )

    return SessionResponse(
        id=new_session.id,
        patient_id=new_session.patient_id,
        title=new_session.title,
        mode=new_session.mode,
        owner_user_id=new_session.owner_user_id,
        created_at=new_session.created_at,
        updated_at=new_session.updated_at,
        message_count=0,
    )


def get_session_messages(
    db: Session,
    session_id: str,
    requesting_user_id: str
) -> List[MessageResponse]:
    """
    Retrieves all messages for a session after verifying user ownership.
    Raises 403 FORBIDDEN if the requesting user does not own the session.
    """
    session = db.scalar(select(ConsultationSession).where(ConsultationSession.id == session_id))
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "SESSION_NOT_FOUND",
                "message": f"Session '{session_id}' not found.",
                "details": "Session must exist before retrieving messages."
            }
        )

    # Ownership check
    if session.owner_user_id != requesting_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "FORBIDDEN",
                "message": "Access denied. You do not own this consultation session.",
            }
        )

    stmt = (
        select(SessionMessage)
        .where(SessionMessage.session_id == session_id)
        .order_by(SessionMessage.created_at.asc())
    )
    messages = db.scalars(stmt).all()
    return [MessageResponse.model_validate(m) for m in messages]


def add_session_message(
    db: Session,
    session_id: str,
    message_in: MessageCreate,
    requesting_user_id: str
) -> MessageResponse:
    """
    Appends a message to a session after verifying user ownership.
    Raises 403 FORBIDDEN if the requesting user does not own the session.
    """
    session = db.scalar(select(ConsultationSession).where(ConsultationSession.id == session_id))
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "SESSION_NOT_FOUND",
                "message": f"Session '{session_id}' not found.",
                "details": "Session must exist before adding messages."
            }
        )

    # Ownership check
    if session.owner_user_id != requesting_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "FORBIDDEN",
                "message": "Access denied. You do not have permission to append messages to this consultation session.",
            }
        )

    msg = SessionMessage(
        session_id=session_id,
        role=message_in.role,
        content=message_in.content,
        mode=message_in.mode,
        citation_ids=message_in.citation_ids,
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return MessageResponse.model_validate(msg)
