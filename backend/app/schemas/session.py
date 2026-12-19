"""
NeuroRecovery Lab - Consultation Session Pydantic v2 Schemas (Batch 03)
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field, ConfigDict


class MessageCreate(BaseModel):
    role: str = Field(description="Message author role ('user', 'assistant', 'system')", pattern="^(user|assistant|system)$")
    content: str = Field(min_length=1, description="Message body text")
    mode: str = Field(default="rag", description="Answering mode ('rag', 'general', 'both')")
    citation_ids: List[str] = Field(default_factory=list, description="Referenced research citation IDs")


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    role: str
    content: str
    mode: str
    citation_ids: List[str]
    created_at: datetime


class SessionCreate(BaseModel):
    patient_id: Optional[str] = Field(default=None, description="Optional synthetic patient identifier (e.g. P-001)", pattern=r"^P-[0-9]{3}$")
    title: Optional[str] = Field(default=None, description="Optional custom session title")
    mode: str = Field(default="rag", description="Initial session mode ('rag', 'general', 'both')")


class SessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: Optional[str] = None
    title: str
    mode: str
    owner_user_id: str = Field(description="Development user identity indicator")
    created_at: datetime
    updated_at: datetime
    message_count: int = Field(default=0, description="Total messages exchanged in this session")
