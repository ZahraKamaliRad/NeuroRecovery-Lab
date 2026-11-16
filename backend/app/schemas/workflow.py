"""Pydantic v2 contracts for the LangGraph orchestration workflow."""

from enum import Enum
from typing import Any, Literal, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend.app.config import settings


class WorkflowQuestionType(str, Enum):
    PATIENT_HISTORY_LOOKUP = "patient_history_lookup"
    RESEARCH_QUESTION = "research_question"
    COMPARISON = "comparison"
    UNSUPPORTED_REQUEST = "unsupported_request"


class WorkflowMode(str, Enum):
    AUTO = "auto"
    GENERAL_KNOWLEDGE = "general_knowledge"
    RAG = "rag"
    BOTH = "both"


class WorkflowStatus(str, Enum):
    COMPLETE = "complete"
    UNSUPPORTED = "unsupported"
    INVALID_PATIENT = "invalid_patient"
    ERROR = "error"


class WorkflowSourceMode(str, Enum):
    NONE = "none"
    GENERAL_KNOWLEDGE = "general_knowledge"
    PATIENT_HISTORY = "patient_history"
    RESEARCH = "research"
    BOTH = "both"


class EvidenceCoverage(str, Enum):
    NOT_ASSESSED = "not_assessed"
    NONE = "none"
    LIMITED = "limited"
    PARTIAL = "partial"
    BROAD = "broad"


class WorkflowRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=3, max_length=2000)
    patient_id: Optional[str] = Field(default=None, min_length=1, max_length=32)
    selected_patient_id: Optional[str] = Field(default=None, min_length=1, max_length=32)
    session_id: Optional[str] = Field(default=None, min_length=1, max_length=36)
    correlation_id: str = Field(default_factory=lambda: str(uuid.uuid4()), min_length=8, max_length=64, pattern=r"^[A-Za-z0-9-]+$")
    mode: WorkflowMode = WorkflowMode.AUTO
    top_k: int = Field(default=settings.RETRIEVAL_DEFAULT_TOP_K, ge=1, le=settings.RETRIEVAL_MAX_TOP_K)
    topics: list[str] = Field(default_factory=list, max_length=8)
    expected_chunk_ids: Optional[list[str]] = Field(default=None, max_length=settings.RETRIEVAL_MAX_TOP_K)

    @field_validator("query", mode="before")
    @classmethod
    def trim_query(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("patient_id", "selected_patient_id", mode="before")
    @classmethod
    def trim_patient_id(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("topics", mode="before")
    @classmethod
    def normalize_topics(cls, value):
        if value is None:
            return []
        if not isinstance(value, list):
            raise ValueError("topics must be a list")
        result = []
        for item in value:
            if not isinstance(item, str):
                raise ValueError("each topic must be a string")
            topic = item.strip().lower()
            if len(topic) > 80:
                raise ValueError("topic labels must be 80 characters or fewer")
            if topic and topic not in result:
                result.append(topic)
        return result

    @field_validator("expected_chunk_ids")
    @classmethod
    def unique_expected_ids(cls, value):
        if value is not None and (len(value) != len(set(value)) or any(not item or len(item) > 80 for item in value)):
            raise ValueError("expected_chunk_ids must contain unique non-empty chunk IDs")
        return value


class PatientFact(BaseModel):
    citation_id: str
    patient_id: str
    section: str
    text: str
    fact_type: Literal["synthetic_patient_fact"] = "synthetic_patient_fact"


class PatientFacts(BaseModel):
    patient_id: str
    display_name: str
    is_synthetic: bool
    facts: list[PatientFact] = Field(default_factory=list)


class RetrievedChunk(BaseModel):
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
    topics: list[str] = Field(default_factory=list)
    similarity: float
    cosine_distance: float


class WorkflowClaim(BaseModel):
    text: str
    basis: Literal["published_research", "synthetic_patient_fact", "general_knowledge"]
    citation_ids: list[str] = Field(default_factory=list)
    support_status: Literal[
        "supported", "partially_supported", "unsupported", "conflicting", "not_corpus_verified", "hypothetical"
    ]


class WorkflowConflict(BaseModel):
    description: str
    citation_ids: list[str] = Field(default_factory=list)


class ExecutionEvent(BaseModel):
    node: str
    status: Literal["completed", "skipped", "failed"]
    reason: str = Field(max_length=300)
    details: dict[str, Any] = Field(default_factory=dict)


class WorkflowModelOutput(BaseModel):
    patient_history_answer: Optional[str] = Field(default=None, max_length=10000)
    research_answer: Optional[str] = Field(default=None, max_length=10000)
    general_knowledge_answer: Optional[str] = Field(default=None, max_length=10000)
    claims: list[WorkflowClaim] = Field(default_factory=list, max_length=40)
    unsupported_claims: list[str] = Field(default_factory=list, max_length=40)
    conflicting_evidence: list[WorkflowConflict] = Field(default_factory=list, max_length=20)
    limitation: Optional[str] = Field(default=None, max_length=3000)
    urgent_safety_flag: bool = False


class WorkflowState(BaseModel):
    """Typed state passed between LangGraph nodes; patient and corpus evidence stay separate."""

    model_config = ConfigDict(extra="forbid")

    query: str
    request_id: str = ""
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    correlation_id: str = ""
    patient_id: Optional[str] = None
    mode: WorkflowMode = WorkflowMode.AUTO
    top_k: int = settings.RETRIEVAL_DEFAULT_TOP_K
    topics: list[str] = Field(default_factory=list)
    expected_chunk_ids: Optional[list[str]] = None
    question_type: Optional[WorkflowQuestionType] = None
    patient_facts: Optional[PatientFacts] = None
    patient_facts_needed: bool = False
    research_evidence: list[RetrievedChunk] = Field(default_factory=list)
    retrieval_needed: bool = False
    retrieval_reason: str = ""
    source_mode: WorkflowSourceMode = WorkflowSourceMode.NONE
    evidence_coverage: EvidenceCoverage = EvidenceCoverage.NOT_ASSESSED
    evidence_assessment: str = ""
    retrieval_settings: Optional[dict[str, Any]] = None
    general_knowledge_answer: Optional[str] = None
    patient_history_answer: Optional[str] = None
    research_answer: Optional[str] = None
    claims: list[WorkflowClaim] = Field(default_factory=list)
    citations: list[RetrievedChunk | PatientFact] = Field(default_factory=list)
    unsupported_claims: list[str] = Field(default_factory=list)
    conflicting_evidence: list[WorkflowConflict] = Field(default_factory=list)
    limitation: Optional[str] = None
    urgent_escalation_message: Optional[str] = None
    workflow_status: WorkflowStatus = WorkflowStatus.COMPLETE
    error_message: Optional[str] = None
    trace: list[ExecutionEvent] = Field(default_factory=list)
    last_node: str = ""
    model_call_count: int = 0


class WorkflowResponse(BaseModel):
    request_id: str
    session_id: Optional[str] = None
    correlation_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    status: WorkflowStatus
    query: str
    mode: WorkflowMode
    patient_id: Optional[str] = None
    question_type: Optional[WorkflowQuestionType] = None
    source_mode: WorkflowSourceMode
    retrieval_used: bool
    retrieval_reason: str
    evidence_coverage: EvidenceCoverage
    evidence_assessment: str
    research_evidence: list[RetrievedChunk] = Field(default_factory=list)
    general_knowledge_answer: Optional[str] = None
    patient_history_answer: Optional[str] = None
    research_answer: Optional[str] = None
    claims: list[WorkflowClaim] = Field(default_factory=list)
    citations: list[RetrievedChunk | PatientFact] = Field(default_factory=list)
    unsupported_claims: list[str] = Field(default_factory=list)
    conflicting_evidence: list[WorkflowConflict] = Field(default_factory=list)
    limitation: Optional[str] = None
    error_message: Optional[str] = None
    urgent_escalation_message: Optional[str] = None
    trace: list[ExecutionEvent] = Field(default_factory=list)
    retrieval_settings: Optional[dict[str, Any]] = None
    score_interpretation: str = (
        "Semantic similarity values rank closeness and are not probabilities that a passage is correct or applicable."
    )
    educational_notice: str = (
        "Educational research only. This workflow does not diagnose, prescribe, or select individualized treatment."
    )

