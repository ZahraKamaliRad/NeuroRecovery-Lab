"""
NeuroRecovery Lab - Research Papers Router (Batch 03)
"""

from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.schemas.paper import ResearchPaperResponse
from backend.app.services.paper_service import list_papers

router = APIRouter(prefix="/papers", tags=["Research Corpus"])


@router.get(
    "",
    response_model=List[ResearchPaperResponse],
    summary="List Authorized Research Guidelines",
    description="Returns the core corpus of authorized research documents (WHO mhGAP 2023, NIDA Principles, Cochrane 2025) used for grounded educational answers."
)
def get_papers(db: Session = Depends(get_db)):
    return list_papers(db)
