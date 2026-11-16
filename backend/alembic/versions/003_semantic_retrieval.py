"""Add pgvector research chunks, topic tags, and ingestion provenance.

Revision ID: 003_semantic_retrieval
Revises: 002_create_user_tables
Create Date: 2026-11-15
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from pgvector.sqlalchemy import Vector


revision: str = "003_semantic_retrieval"
down_revision: Union[str, None] = "002_create_user_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "retrieval_embedding_profiles",
        sa.Column("id", sa.SmallInteger(), nullable=False),
        sa.Column("provider", sa.String(length=80), nullable=False),
        sa.Column("model_name", sa.String(length=255), nullable=False),
        sa.Column("model_version", sa.String(length=128), nullable=False),
        sa.Column("embedding_dimension", sa.Integer(), nullable=False),
        sa.Column("library_version", sa.String(length=80), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.CheckConstraint("id = 1", name="ck_retrieval_profile_singleton"),
        sa.CheckConstraint("embedding_dimension = 384", name="ck_retrieval_profile_dimension"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "retrieval_ingestion_runs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("provider", sa.String(length=80), nullable=False),
        sa.Column("model_name", sa.String(length=255), nullable=False),
        sa.Column("model_version", sa.String(length=128), nullable=False),
        sa.Column("embedding_dimension", sa.Integer(), nullable=False),
        sa.Column("library_version", sa.String(length=80), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("batch_size", sa.Integer(), nullable=False),
        sa.Column("source_files", postgresql.JSONB(), nullable=False),
        sa.Column("total_chunks", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("embedded_chunks", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("failed_chunks", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("failed_items", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("error_summary", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "research_chunks",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("source_key", sa.String(length=100), nullable=False),
        sa.Column("source_file", sa.String(length=255), nullable=False),
        sa.Column("source_sha256", sa.String(length=64), nullable=False),
        sa.Column("document_title", sa.String(length=512), nullable=False),
        sa.Column("section", sa.String(length=512), nullable=False),
        sa.Column("page_start", sa.Integer(), nullable=False),
        sa.Column("page_end", sa.Integer(), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("chunk_text", sa.Text(), nullable=False),
        sa.Column("embedding", Vector(384), nullable=False),
        sa.Column("embedding_dimension", sa.Integer(), nullable=False),
        sa.Column("embedding_model_name", sa.String(length=255), nullable=False),
        sa.Column("embedding_model_version", sa.String(length=128), nullable=False),
        sa.Column("embedding_library_version", sa.String(length=80), nullable=False),
        sa.Column("ingestion_run_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.CheckConstraint("embedding_dimension = 384", name="ck_research_chunk_dimension"),
        sa.ForeignKeyConstraint(["ingestion_run_id"], ["retrieval_ingestion_runs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "source_key", "source_sha256", "chunk_index",
            name="uq_research_chunk_source_revision_index",
        ),
    )
    op.create_index("ix_research_chunks_source_key", "research_chunks", ["source_key"])

    op.create_table(
        "research_chunk_topics",
        sa.Column("chunk_id", sa.String(length=36), nullable=False),
        sa.Column("topic", sa.String(length=80), nullable=False),
        sa.ForeignKeyConstraint(["chunk_id"], ["research_chunks.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("chunk_id", "topic"),
    )
    op.create_index(
        "ix_research_chunk_topics_topic_chunk",
        "research_chunk_topics",
        ["topic", "chunk_id"],
    )

    # A single active profile and trigger guard prevent accidental vector-space mixing.
    op.execute(
        """
        CREATE OR REPLACE FUNCTION enforce_retrieval_embedding_profile()
        RETURNS trigger AS $$
        DECLARE active_profile retrieval_embedding_profiles%ROWTYPE;
        BEGIN
            SELECT * INTO active_profile
            FROM retrieval_embedding_profiles
            WHERE id = 1
            FOR SHARE;
            IF NOT FOUND THEN
                RAISE EXCEPTION 'retrieval embedding profile must be registered before inserting chunks';
            END IF;
            IF NEW.embedding_model_name <> active_profile.model_name
               OR NEW.embedding_model_version <> active_profile.model_version
               OR NEW.embedding_dimension <> active_profile.embedding_dimension
               OR NEW.embedding_library_version <> active_profile.library_version THEN
                RAISE EXCEPTION 'chunk embedding metadata does not match the active retrieval profile';
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_research_chunks_embedding_profile
        BEFORE INSERT OR UPDATE OF embedding, embedding_dimension, embedding_model_name,
             embedding_model_version, embedding_library_version
        ON research_chunks
        FOR EACH ROW EXECUTE FUNCTION enforce_retrieval_embedding_profile()
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_research_chunks_embedding_profile ON research_chunks")
    op.execute("DROP FUNCTION IF EXISTS enforce_retrieval_embedding_profile()")
    op.drop_index("ix_research_chunk_topics_topic_chunk", table_name="research_chunk_topics")
    op.drop_table("research_chunk_topics")
    op.drop_index("ix_research_chunks_source_key", table_name="research_chunks")
    op.drop_table("research_chunks")
    op.drop_table("retrieval_ingestion_runs")
    op.drop_table("retrieval_embedding_profiles")
    # Keep the shared pgvector extension installed; other schemas may use it.
