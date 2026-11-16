"""Contracts for educational, evidence-aware question answering."""

from enum import Enum
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from backend.app.config import settings
from backend.app.schemas.retrieval import RetrievalSettingsResponse


class AnswerMode(str, Enum):
    GENERAL_KNOWLEDGE = "general_knowledge"
    RAG = "rag"
    BOTH = "both"


class AssistantAnswerRequest(BaseModel):
    query: str = Field(min_length=3, max_length=2000)
    mode: AnswerMode = AnswerMode.RAG
    top_k: int = Field(default=settings.RETRIEVAL_DEFAULT_TOP_K, ge=1, le=settings.RETRIEVAL_MAX_TOP_K)
    topics: List[str] = Field(default_factory=list, max_length=8)
    expected_chunk_ids: Optional[List[str]] = Field(default=None, max_length=settings.RETRIEVAL_MAX_TOP_K)
    synthetic_patient_context: Optional[str] = Field(default=None, max_length=5000)

    @field_validator("query", mode="before")
    @classmethod
    def trim_query(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("topics", mode="before")
    @classmethod
    def normalize_topics(cls, value):
        if value is None:
            return []
        if not isinstance(value, list):
            raise ValueError("topics must be a list")
        result = []
        for topic in value:
            if not isinstance(topic, str):
                raise ValueError("each topic must be a string")
            topic = topic.strip().lower()
            if len(topic) > 80:
                raise ValueError("topic labels must be 80 characters or fewer")
            if topic and topic not in result:
                result.append(topic)
        return result

    @field_validator("expected_chunk_ids")
    @classmethod
    def validate_ids(cls, value):
        if value is not None and (len(value) != len(set(value)) or any(not item or len(item) > 80 for item in value)):
            raise ValueError("expected_chunk_ids must contain unique non-empty chunk IDs")
        return value

    @field_validator("synthetic_patient_context")
    @classmethod
    def trim_context(cls, value):
        return value.strip() if isinstance(value, str) else value

    @model_validator(mode="after")
    def validate_mode_fields(self):
        if self.mode == AnswerMode.GENERAL_KNOWLEDGE and self.expected_chunk_ids:
            raise ValueError("General Knowledge mode does not accept corpus chunk IDs")
        return self


class AnswerClaim(BaseModel):
    text: str
    basis: Literal["research_finding", "general_knowledge", "hypothetical_patient_fact"]
    citation_ids: List[str] = Field(default_factory=list)
    evidence_status: Literal[
        "supported_by_citation", "partially_supported", "unsupported", "conflicting",
        "not_corpus_verified", "hypothetical"
    ]


class AnswerConflict(BaseModel):
    description: str
    citation_ids: List[str] = Field(default_factory=list)


class AnswerSource(BaseModel):
    citation_id: str
    chunk_id: str
    source_key: str
    source_file: str
    source_url: str
    document_title: str
    section: str
    page_start: int
    page_end: int
    chunk_text: str
    similarity: float
    cosine_distance: float


class AssistantAnswerResponse(BaseModel):
    mode: AnswerMode
    query: str
    model: str
    general_knowledge_answer: Optional[str] = None
    research_evidence_answer: Optional[str] = None
    claims: List[AnswerClaim] = Field(default_factory=list)
    unsupported_claims: List[str] = Field(default_factory=list)
    conflicting_evidence: List[AnswerConflict] = Field(default_factory=list)
    sources: List[AnswerSource] = Field(default_factory=list)
    retrieval_settings: Optional[RetrievalSettingsResponse] = None
    limitation: Optional[str] = None
    synthetic_patient_context_included: bool = False
    urgent_escalation_message: Optional[str] = None
    educational_notice: str = (
        "For education and research discussion only. Not a diagnosis, prescription, or individualized treatment decision."
    )


class ModelAnswerClaim(BaseModel):
    text: str = Field(min_length=1, max_length=3000)
    basis: Literal["research_finding", "general_knowledge", "hypothetical_patient_fact"]
    citation_ids: List[str] = Field(default_factory=list, max_length=12)
    evidence_status: Literal[
        "supported_by_citation", "partially_supported", "unsupported", "conflicting",
        "not_corpus_verified", "hypothetical"
    ]


class ModelAnswerConflict(BaseModel):
    description: str = Field(min_length=1, max_length=2000)
    citation_ids: List[str] = Field(default_factory=list, max_length=12)


class ModelAnswerPayload(BaseModel):
    general_knowledge_answer: Optional[str] = Field(default=None, max_length=12000)
    research_evidence_answer: Optional[str] = Field(default=None, max_length=12000)
    claims: List[ModelAnswerClaim] = Field(default_factory=list, max_length=40)
    unsupported_claims: List[str] = Field(default_factory=list, max_length=40)
    conflicting_evidence: List[ModelAnswerConflict] = Field(default_factory=list, max_length=20)
    limitation: Optional[str] = Field(default=None, max_length=3000)
    urgent_safety_flag: bool = False

