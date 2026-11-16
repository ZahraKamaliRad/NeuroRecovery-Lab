"""Semantic search endpoint over the indexed research PDFs."""

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.schemas.retrieval import RetrievalSearchRequest, RetrievalSearchResponse
from backend.app.services.embedding_service import EmbeddingConfigurationError, EmbeddingError
from backend.app.services.ingestion_service import DEFAULT_PAPERS_DIR, DOCUMENT_MANIFEST
from backend.app.services.retrieval_service import RetrievalServiceError, search_research_chunks


router = APIRouter(prefix="/retrieval", tags=["Semantic Retrieval"])


@router.get("/sources/{source_file}", include_in_schema=False)
def get_source_pdf(source_file: str):
    """Serve only known corpus PDFs so citations can open their original source."""
    if source_file not in DOCUMENT_MANIFEST or Path(source_file).name != source_file:
        raise HTTPException(status_code=404, detail="Source document not found")
    source_path = DEFAULT_PAPERS_DIR / source_file
    if not source_path.is_file():
        raise HTTPException(status_code=404, detail="Source document not found")
    return FileResponse(
        source_path,
        media_type="application/pdf",
        filename=source_file,
        content_disposition_type="inline",
    )


@router.post(
    "/search",
    response_model=RetrievalSearchResponse,
    summary="Search the research corpus semantically",
    description=(
        "Embeds a validated English research question with the corpus embedding profile and "
        "returns exact PDF passages ranked by PostgreSQL pgvector cosine distance. "
        "Similarity scores are rankings, not probabilities of correctness."
    ),
)
def post_retrieval_search(
    payload: RetrievalSearchRequest,
    db: Session = Depends(get_db),
) -> RetrievalSearchResponse:
    try:
        return search_research_chunks(
            db,
            query=payload.query,
            top_k=payload.top_k,
            topics=payload.topics,
        )
    except RetrievalServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": str(exc)},
        ) from exc
    except EmbeddingError as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "EMBEDDING_ERROR", "message": str(exc)},
        ) from exc
