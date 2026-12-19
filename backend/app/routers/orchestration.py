"""HTTP endpoints for the LangGraph workflow and its safe execution trace."""

import json
import logging
from typing import Iterator

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from backend.app.database import SessionLocal, get_db
from backend.app.auth_deps import get_optional_user
from backend.app.models.user import User
from backend.app.schemas.session import SessionCreate
from backend.app.schemas.workflow import WorkflowRequest, WorkflowResponse
from backend.app.services.audit_service import require_owned_session
from backend.app.services.session_service import create_session
from backend.app.services.workflow_service import (
    iter_workflow_states,
    run_workflow,
    workflow_progress_payload,
    workflow_response_from_state,
)


logger = logging.getLogger("neurorecovery.orchestration")
router = APIRouter(prefix="/orchestration", tags=["LangGraph Orchestration"])


def _prepare_audit_context(payload: WorkflowRequest, db: Session, current_user: User | None):
    if current_user is None:
        if payload.session_id:
            raise HTTPException(status_code=401, detail={"code": "UNAUTHENTICATED", "message": "Sign in to use a private audit session."})
        return payload, None
    if payload.session_id:
        session = require_owned_session(db, session_id=payload.session_id, user_id=current_user.id)
        selected_patient_id = payload.selected_patient_id or payload.patient_id
        if selected_patient_id and session.patient_id != selected_patient_id:
            raise HTTPException(status_code=409, detail={"code": "SESSION_CASE_MISMATCH", "message": "Start a session for the selected synthetic case."})
        return payload, current_user.id
    session = create_session(
        db,
        SessionCreate(patient_id=payload.selected_patient_id or payload.patient_id, title=None, mode=payload.mode.value),
        owner_user_id=current_user.id,
    )
    return payload.model_copy(update={"session_id": session.id}), current_user.id


@router.post(
    "/run",
    response_model=WorkflowResponse,
    summary="Run the traceable patient and research workflow",
    description=(
        "Classifies the question, conditionally retrieves pgvector passages, assesses evidence, "
        "generates a structured response, validates citation IDs, and returns a concise execution trace."
    ),
)
def run_orchestration(
    payload: WorkflowRequest,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
) -> WorkflowResponse:
    try:
        request, user_id = _prepare_audit_context(payload, db, current_user)
        return run_workflow(db, request, user_id=user_id)
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("LangGraph run failed (%s)", type(exc).__name__)
        raise HTTPException(status_code=500, detail="The workflow could not complete safely. Try again later.") from exc


def workflow_event_stream(payload: WorkflowRequest, user_id: str | None = None) -> Iterator[str]:
    """Yield safe progress events and a final response; kept separate for direct tests."""
    with SessionLocal() as db:
        try:
            final_state = None
            for state in iter_workflow_states(db, payload, user_id=user_id):
                final_state = state
                event = workflow_progress_payload(state)
                yield f"data: {json.dumps(event, ensure_ascii=False, default=str)}\n\n"
            if final_state is None:
                yield f"data: {json.dumps({'type': 'error', 'message': 'Workflow returned no state.'})}\n\n"
                return
            result = workflow_response_from_state(final_state).model_dump(mode="json")
            yield f"data: {json.dumps({'type': 'complete', 'result': result}, ensure_ascii=False, default=str)}\n\n"
        except Exception as exc:
            logger.error("LangGraph stream failed (%s)", type(exc).__name__)
            yield f"data: {json.dumps({'type': 'error', 'message': 'The workflow failed before completion.'})}\n\n"


@router.post(
    "/stream",
    summary="Stream workflow progress and the final structured answer",
    description=(
        "Sends SSE progress records after graph nodes complete, then a final response. "
        "Progress events contain trace summaries and retrieved evidence, never prompts or chain-of-thought."
    ),
)
def stream_orchestration(
    payload: WorkflowRequest,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    request, user_id = _prepare_audit_context(payload, db, current_user)
    return StreamingResponse(
        workflow_event_stream(request, user_id=user_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )

