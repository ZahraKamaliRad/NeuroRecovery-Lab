"""Audit timeline and consent-aware activity report contracts."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class AuditEventResponse(BaseModel):
    event_id: str
    timestamp: datetime
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    correlation_id: Optional[str] = None
    event_type: str
    metadata: dict = Field(default_factory=dict)


class AuditEventListResponse(BaseModel):
    session_id: str
    events: list[AuditEventResponse]
    total: int
    limit: int
    offset: int


class AuditFeedbackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    correlation_id: Optional[str] = Field(default=None, max_length=64)
    rating: int = Field(ge=1, le=5)
    helpful: bool
    category: Optional[Literal["accuracy", "relevance", "safety", "clarity", "other"]] = None


class GmailReportStatusResponse(BaseModel):
    feature_enabled: bool
    consented: bool
    scope: str
    message: Optional[str] = None


class GmailReportDeliveryResponse(BaseModel):
    status: Literal["sent", "failed", "blocked"]
    message: str
    event_id: Optional[str] = None
