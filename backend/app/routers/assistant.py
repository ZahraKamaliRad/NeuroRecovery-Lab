"""Educational answer API; corpus retrieval and citation validation are enforced server-side."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.schemas.assistant import AssistantAnswerRequest, AssistantAnswerResponse
from backend.app.services.answer_service import AnswerServiceError, answer_question


router = APIRouter(prefix="/assistant", tags=["Educational Assistant"])


@router.post(
    "/answer",
    response_model=AssistantAnswerResponse,
    summary="Answer an educational question with explicit evidence mode",
    description=(
        "Supports general_knowledge, rag, and both. RAG modes retrieve and validate corpus sources on the server. "
        "Citations identify source passages; they do not guarantee correctness."
    ),
)
def post_answer(
    payload: AssistantAnswerRequest,
    db: Session = Depends(get_db),
) -> AssistantAnswerResponse:
    try:
        return answer_question(db, payload)
    except AnswerServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": str(exc)},
        ) from exc

