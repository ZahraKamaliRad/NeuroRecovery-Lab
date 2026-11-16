"""Exact cosine retrieval over the small, version-locked PostgreSQL corpus."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload
from urllib.parse import quote

from backend.app.config import settings
from backend.app.models.retrieval import (
    RetrievalEmbeddingProfile,
    ResearchChunk,
    ResearchChunkTopic,
)
from backend.app.schemas.retrieval import (
    RetrievalResult,
    RetrievalSearchResponse,
    RetrievalSettingsResponse,
)
from backend.app.services.embedding_service import EmbeddingError, EmbeddingModel, get_embedding_model
from backend.app.services.ingestion_service import _same_profile, _validate_vector


class RetrievalServiceError(RuntimeError):
    def __init__(self, code: str, message: str, status_code: int):
        super().__init__(message)
        self.code = code
        self.status_code = status_code


def search_research_chunks(
    db: Session,
    *,
    query: str,
    top_k: int,
    topics: list[str] | None = None,
    model: EmbeddingModel | None = None,
) -> RetrievalSearchResponse:
    if db.get_bind().dialect.name != "postgresql":
        raise RetrievalServiceError(
            "POSTGRESQL_REQUIRED",
            "Semantic retrieval requires PostgreSQL with the pgvector extension; the current database is not PostgreSQL.",
            503,
        )

    profile = db.get(RetrievalEmbeddingProfile, 1)
    if profile is None:
        raise RetrievalServiceError(
            "CORPUS_NOT_EMBEDDED",
            "The research corpus has not been embedded. Run `python -m backend.retrieval_cli embed` first.",
            503,
        )

    model = model or get_embedding_model()
    if model.info.dimension != profile.embedding_dimension:
        raise RetrievalServiceError(
            "EMBEDDING_DIMENSION_MISMATCH",
            "The query embedding dimension differs from the indexed corpus dimension.",
            409,
        )
    if not _same_profile(profile, model.info):
        raise RetrievalServiceError(
            "EMBEDDING_PROFILE_MISMATCH",
            "The API embedding model does not match the corpus model/version. Use the ingestion model settings or rebuild the corpus.",
            409,
        )
    try:
        query_vectors = model.embed([query])
        if len(query_vectors) != 1:
            raise EmbeddingError(
                f"Embedding provider returned {len(query_vectors)} query vectors; expected 1"
            )
        query_vector = _validate_vector(query_vectors[0], profile.embedding_dimension)
    except EmbeddingError as exc:
        raise RetrievalServiceError(
            "QUERY_EMBEDDING_FAILED",
            f"Could not create a valid query embedding: {exc}",
            503,
        ) from exc

    normalized_topics = sorted({topic.strip().lower() for topic in (topics or []) if topic.strip()})
    distance = ResearchChunk.embedding.cosine_distance(query_vector).label("cosine_distance")
    stmt = (
        select(ResearchChunk, distance)
        .options(selectinload(ResearchChunk.topic_links))
        .where(ResearchChunk.embedding_model_name == profile.model_name)
        .where(ResearchChunk.embedding_model_version == profile.model_version)
        .where(ResearchChunk.embedding_dimension == profile.embedding_dimension)
    )
    if normalized_topics:
        matching_chunk_ids = select(ResearchChunkTopic.chunk_id).where(
            ResearchChunkTopic.topic.in_(normalized_topics)
        )
        stmt = stmt.where(ResearchChunk.id.in_(matching_chunk_ids))

    stmt = stmt.order_by(distance.asc(), ResearchChunk.id.asc()).limit(top_k)
    rows = db.execute(stmt).all()
    corpus_count = db.scalar(
        select(func.count()).select_from(ResearchChunk).where(
            ResearchChunk.embedding_model_name == profile.model_name,
            ResearchChunk.embedding_model_version == profile.model_version,
            ResearchChunk.embedding_dimension == profile.embedding_dimension,
        )
    ) or 0

    results = []
    for chunk, raw_distance in rows:
        cosine_distance = float(raw_distance)
        results.append(
            RetrievalResult(
                chunk_id=chunk.id,
                citation_id=f"CIT-{chunk.id}",
                source_key=chunk.source_key,
                source_file=chunk.source_file,
                source_url=f"{settings.API_PREFIX}/retrieval/sources/{quote(chunk.source_file)}",
                document_title=chunk.document_title,
                section=chunk.section,
                page_start=chunk.page_start,
                page_end=chunk.page_end,
                chunk_index=chunk.chunk_index,
                chunk_text=chunk.chunk_text,
                topics=sorted(link.topic for link in chunk.topic_links),
                cosine_distance=cosine_distance,
                similarity=1.0 - cosine_distance,
            )
        )

    return RetrievalSearchResponse(
        query=query,
        results=results,
        retrieval_settings=RetrievalSettingsResponse(
            provider=profile.provider,
            model_name=profile.model_name,
            model_version=profile.model_version,
            library_version=profile.library_version,
            embedding_dimension=profile.embedding_dimension,
            top_k=top_k,
            topics=normalized_topics,
            corpus_chunk_count=corpus_count,
        ),
    )
