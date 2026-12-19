"""
NeuroRecovery Lab - Research Paper Service (Batch 03)
"""

from typing import List
from sqlalchemy.orm import Session
from sqlalchemy import select
from backend.app.models.paper import ResearchPaper
from backend.app.schemas.paper import ResearchPaperResponse


def list_papers(db: Session) -> List[ResearchPaperResponse]:
    """Retrieves all authorized research guideline papers."""
    stmt = select(ResearchPaper).order_by(ResearchPaper.publication_year.desc())
    papers = db.scalars(stmt).all()
    return [ResearchPaperResponse.model_validate(p) for p in papers]
