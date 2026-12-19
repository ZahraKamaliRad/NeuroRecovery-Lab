"""
NeuroRecovery Lab - Authorized Research Papers Models & Registry (Batch 03)
Represents authorized medical and clinical guideline papers.
"""

from sqlalchemy import Column, String, Integer, Text, DateTime, func
from backend.app.database import Base


class ResearchPaper(Base):
    __tablename__ = "research_papers"

    id = Column(String(50), primary_key=True)
    title = Column(String(300), nullable=False)
    short_title = Column(String(100), nullable=False)
    authors = Column(String(200), nullable=False)
    publication_year = Column(Integer, nullable=False)
    doi = Column(String(100), nullable=True)
    publisher = Column(String(150), nullable=False)
    summary = Column(Text, nullable=False)
    topics = Column(String(300), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
