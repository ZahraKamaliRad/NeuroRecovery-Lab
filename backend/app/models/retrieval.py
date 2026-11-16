"""Persistent corpus chunks and embedding provenance for semantic retrieval."""

import uuid

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import relationship
from sqlalchemy.types import UserDefinedType
from sqlalchemy.dialects.postgresql import JSONB

from backend.app.database import Base


try:
    from pgvector.sqlalchemy import Vector
except ImportError:  # Keep the SQLite-only patient API usable before extras are installed.
    from sqlalchemy import Float

    class Vector(UserDefinedType):
        cache_ok = True

        def __init__(self, dimensions: int):
            self.dimensions = dimensions

        def get_col_spec(self, **kw):
            return f"vector({self.dimensions})"

        def bind_processor(self, dialect):
            def process(value):
                if value is None:
                    return None
                return "[" + ",".join(format(float(item), ".9g") for item in value) + "]"
            return process

        class comparator_factory(UserDefinedType.Comparator):
            def cosine_distance(self, other):
                return self.op("<=>", return_type=Float)(other)


EMBEDDING_DIMENSION = 384
PORTABLE_JSON_TYPE = JSON().with_variant(JSONB(), "postgresql")
VECTOR_TYPE = Vector(EMBEDDING_DIMENSION).with_variant(JSON(), "sqlite")


class RetrievalEmbeddingProfile(Base):
    """One active vector space per corpus; prevents cross-model comparisons."""

    __tablename__ = "retrieval_embedding_profiles"
    __table_args__ = (
        CheckConstraint("id = 1", name="ck_retrieval_profile_singleton"),
        CheckConstraint(
            f"embedding_dimension = {EMBEDDING_DIMENSION}",
            name="ck_retrieval_profile_dimension",
        ),
    )

    id = Column(SmallInteger, primary_key=True, default=1)
    provider = Column(String(80), nullable=False)
    model_name = Column(String(255), nullable=False)
    model_version = Column(String(128), nullable=False)
    embedding_dimension = Column(Integer, nullable=False)
    library_version = Column(String(80), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class RetrievalIngestionRun(Base):
    """Auditable metadata and failure details for each corpus embedding run."""

    __tablename__ = "retrieval_ingestion_runs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    provider = Column(String(80), nullable=False)
    model_name = Column(String(255), nullable=False)
    model_version = Column(String(128), nullable=False)
    embedding_dimension = Column(Integer, nullable=False)
    library_version = Column(String(80), nullable=False)
    status = Column(String(20), nullable=False, default="running")
    batch_size = Column(Integer, nullable=False)
    source_files = Column(PORTABLE_JSON_TYPE, nullable=False, default=list)
    total_chunks = Column(Integer, nullable=False, default=0)
    embedded_chunks = Column(Integer, nullable=False, default=0)
    failed_chunks = Column(Integer, nullable=False, default=0)
    failed_items = Column(PORTABLE_JSON_TYPE, nullable=False, default=list)
    error_summary = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)

    chunks = relationship("ResearchChunk", back_populates="ingestion_run")


class ResearchChunk(Base):
    """Text extracted from a source PDF together with its source and vector."""

    __tablename__ = "research_chunks"
    __table_args__ = (
        UniqueConstraint(
            "source_key", "source_sha256", "chunk_index",
            name="uq_research_chunk_source_revision_index",
        ),
        CheckConstraint(
            f"embedding_dimension = {EMBEDDING_DIMENSION}",
            name="ck_research_chunk_dimension",
        ),
        Index("ix_research_chunks_source_key", "source_key"),
    )

    id = Column(String(36), primary_key=True)
    source_key = Column(String(100), nullable=False)
    source_file = Column(String(255), nullable=False)
    source_sha256 = Column(String(64), nullable=False)
    document_title = Column(String(512), nullable=False)
    section = Column(String(512), nullable=False)
    page_start = Column(Integer, nullable=False)
    page_end = Column(Integer, nullable=False)
    chunk_index = Column(Integer, nullable=False)
    chunk_text = Column(Text, nullable=False)
    embedding = Column(VECTOR_TYPE, nullable=False)
    embedding_dimension = Column(Integer, nullable=False)
    embedding_model_name = Column(String(255), nullable=False)
    embedding_model_version = Column(String(128), nullable=False)
    embedding_library_version = Column(String(80), nullable=False)
    ingestion_run_id = Column(
        String(36), ForeignKey("retrieval_ingestion_runs.id", ondelete="CASCADE"), nullable=False
    )
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    ingestion_run = relationship("RetrievalIngestionRun", back_populates="chunks")
    topic_links = relationship(
        "ResearchChunkTopic", back_populates="chunk", cascade="all, delete-orphan"
    )


class ResearchChunkTopic(Base):
    """Normalized tags used for exact, optional topic filtering."""

    __tablename__ = "research_chunk_topics"
    __table_args__ = (
        Index("ix_research_chunk_topics_topic_chunk", "topic", "chunk_id"),
    )

    chunk_id = Column(
        String(36), ForeignKey("research_chunks.id", ondelete="CASCADE"), primary_key=True
    )
    topic = Column(String(80), primary_key=True)
    chunk = relationship("ResearchChunk", back_populates="topic_links")
