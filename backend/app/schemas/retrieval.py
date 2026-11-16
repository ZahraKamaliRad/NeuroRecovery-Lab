"""Validated request and response contracts for corpus retrieval."""

from typing import List

from pydantic import BaseModel, Field, field_validator

from backend.app.config import settings


class RetrievalSearchRequest(BaseModel):
    query: str = Field(min_length=3, max_length=2000, description="Research question in English")
    top_k: int = Field(
        default=settings.RETRIEVAL_DEFAULT_TOP_K,
        ge=1,
        le=settings.RETRIEVAL_MAX_TOP_K,
        description="Maximum number of chunks to retrieve",
    )
    topics: List[str] = Field(
        default_factory=list,
        max_length=8,
        description="Optional any-match topic filters, such as alcohol or opioids",
    )

    @field_validator("query", mode="before")
    @classmethod
    def strip_query(cls, value):
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("topics", mode="before")
    @classmethod
    def normalize_topics(cls, value):
        if value is None:
            return []
        if not isinstance(value, list):
            raise ValueError("topics must be a list of topic labels")
        normalized = []
        for topic in value:
            if not isinstance(topic, str):
                raise ValueError("each topic must be a string")
            topic = topic.strip().lower()
            if not topic:
                continue
            if len(topic) > 80:
                raise ValueError("topic labels must be 80 characters or fewer")
            if topic not in normalized:
                normalized.append(topic)
        return normalized


class RetrievalResult(BaseModel):
    chunk_id: str
    citation_id: str | None = None
    source_key: str
    source_file: str
    source_url: str | None = None
    document_title: str
    section: str
    page_start: int
    page_end: int
    chunk_index: int
    chunk_text: str
    topics: List[str]
    cosine_distance: float
    similarity: float


class RetrievalSettingsResponse(BaseModel):
    provider: str
    model_name: str
    model_version: str
    library_version: str
    embedding_dimension: int
    distance_metric: str = "cosine"
    ordering: str = "cosine_distance_ascending_then_chunk_id"
    search_strategy: str = "exact_scan"
    top_k: int
    topics: List[str]
    corpus_chunk_count: int


class RetrievalSearchResponse(BaseModel):
    query: str
    results: List[RetrievalResult]
    retrieval_settings: RetrievalSettingsResponse
    score_interpretation: str = (
        "Cosine similarity and distance rank semantic closeness; they are not probabilities "
        "that a passage is correct or applicable."
    )
