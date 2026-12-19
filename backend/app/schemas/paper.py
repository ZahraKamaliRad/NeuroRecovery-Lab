"""
NeuroRecovery Lab - Research Paper Schemas (Batch 03)
"""

from typing import List, Optional
from pydantic import BaseModel, ConfigDict


class ResearchPaperResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    short_title: str
    authors: str
    publication_year: int
    doi: Optional[str] = None
    publisher: str
    summary: str
    topics: str
