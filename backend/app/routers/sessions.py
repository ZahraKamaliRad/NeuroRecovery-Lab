"""
NeuroRecovery Lab - Consultation Sessions Router (Batch 04)
Protected endpoints requiring Google OAuth authentication and enforcing strict
multi-tenant user ownership isolation for sessions and messages.
"""

from typing import Annotated, List
from fastapi import APIRouter, Depends, Query, Path, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models.user import User
from backend.app.auth_deps import get_current_user
from backend.app.schemas.common import PaginatedResponse, PaginationMeta, ErrorResponse
from backend.app.schemas.session import (
    SessionCreate,
    SessionResponse,
    MessageCreate,
    MessageResponse,
)
from backend.app.services.session_service import (
    list_sessions,
    create_session,
    get_session_messages,
    add_session_message,
)

router = APIRouter(prefix="/sessions", tags=["Consultation Sessions"])


@router.get(
    "",
    response_model=PaginatedResponse[SessionResponse],
    responses={
        401: {"model": ErrorResponse, "description": "Unauthenticated"},
    },
    summary="List Consultation Sessions",
    description="Lists recent consultation sessions owned by the authenticated student or researcher."
)
def get_sessions(
    limit: Annotated[int, Query(ge=1, le=100, description="Maximum sessions to return")] = 20,
    offset: Annotated[int, Query(ge=0, description="Items to skip")] = 0,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items, total = list_sessions(db, owner_user_id=current_user.id, limit=limit, offset=offset)
    return PaginatedResponse(
        items=items,
        meta=PaginationMeta(
            total=total,
            limit=limit,
            offset=offset,
            has_more=(offset + len(items)) < total,
        )
    )


@router.post(
    "",
    response_model=SessionResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"model": ErrorResponse, "description": "Unauthenticated"},
        404: {"model": ErrorResponse, "description": "Patient not found"},
    },
    summary="Create Consultation Session",
    description="Initializes a new consultation session linked to a synthetic patient case, owned by the authenticated user."
)
def create_new_session(
    session_in: SessionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return create_session(db, session_in=session_in, owner_user_id=current_user.id)


@router.get(
    "/{session_id}/messages",
    response_model=List[MessageResponse],
    responses={
        401: {"model": ErrorResponse, "description": "Unauthenticated"},
        403: {"model": ErrorResponse, "description": "Forbidden - Session owned by another user"},
        404: {"model": ErrorResponse, "description": "Session not found"},
    },
    summary="Get Session Messages",
    description="Retrieves message exchange history for a consultation session owned by the authenticated user."
)
def get_messages(
    session_id: str = Path(..., description="Unique consultation session identifier"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_session_messages(db, session_id=session_id, requesting_user_id=current_user.id)


@router.post(
    "/{session_id}/messages",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"model": ErrorResponse, "description": "Unauthenticated"},
        403: {"model": ErrorResponse, "description": "Forbidden - Session owned by another user"},
        404: {"model": ErrorResponse, "description": "Session not found"},
    },
    summary="Add Session Message",
    description="Appends an inquiry or assistant response to a consultation session owned by the authenticated user."
)
def post_message(
    message_in: MessageCreate,
    session_id: str = Path(..., description="Unique consultation session identifier"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return add_session_message(
        db,
        session_id=session_id,
        message_in=message_in,
        requesting_user_id=current_user.id
    )
