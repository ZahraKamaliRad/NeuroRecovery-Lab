"""Deterministic unit tests for chunk splitting, embedding retries, and pgvector SQL."""

import unittest

from sqlalchemy import select
from sqlalchemy.dialects import postgresql

from backend.app.models.retrieval import ResearchChunk
from backend.app.services.embedding_service import EmbeddingError, EmbeddingModelInfo
from backend.app.services.ingestion_service import (
    ChunkDraft,
    embed_drafts_in_batches,
    _split_page_sections,
    _split_words,
)


class FakeEmbeddingModel:
    def __init__(self, dimension=384, fail_attempts=0, always_fail=False):
        self.info = EmbeddingModelInfo(
            provider="test",
            model_name="test/model",
            model_version="test-commit-1234567",
            dimension=dimension,
            library_version="test",
        )
        self.fail_attempts = fail_attempts
        self.always_fail = always_fail
        self.calls = 0

    def embed(self, texts):
        self.calls += 1
        if self.always_fail or self.calls <= self.fail_attempts:
            raise RuntimeError("temporary embedding provider error")
        return [[0.01] * self.info.dimension for _ in texts]


def make_draft(index=0):
    return ChunkDraft(
        id=f"chunk-{index:03d}",
        source_key="test_doc",
        source_file="test.pdf",
        source_sha256="f" * 64,
        document_title="Test document",
        section="Test section",
        page_start=4,
        page_end=4,
        chunk_index=index,
        chunk_text="A test passage.",
        topics=("test",),
    )


class TestRetrievalComponents(unittest.TestCase):
    def test_chunk_windows_are_deterministic_and_overlap(self):
        words = " ".join(f"w{i}" for i in range(12))
        chunks = _split_words(words, max_words=5, overlap_words=2)
        self.assertEqual(chunks, ["w0 w1 w2 w3 w4", "w3 w4 w5 w6 w7", "w6 w7 w8 w9 w10", "w9 w10 w11"])

    def test_page_chunks_keep_the_nearest_detected_section(self):
        sections = _split_page_sections(
            ["This introduction starts here.", "Chapter 1 Overview", "Overview text", "Chapter 2 Methods", "Methods text"],
            "Document introduction",
        )
        self.assertEqual([section for section, _lines in sections], [
            "Document introduction", "Chapter 1 Overview", "Chapter 2 Methods"
        ])
        self.assertEqual(sections[1][1], ["Chapter 1 Overview", "Overview text"])

    def test_transient_batch_failure_retries_and_returns_vectors(self):
        model = FakeEmbeddingModel(fail_attempts=1)
        delays = []
        vectors = embed_drafts_in_batches(
            [make_draft(0), make_draft(1)],
            model,
            batch_size=2,
            max_retries=2,
            retry_delay_seconds=0.25,
            sleep=delays.append,
        )
        self.assertEqual(model.calls, 2)
        self.assertEqual(delays, [0.25])
        self.assertEqual(len(vectors), 2)
        self.assertEqual(len(vectors[0]), 384)

    def test_exhausted_retries_report_chunk_and_page(self):
        model = FakeEmbeddingModel(always_fail=True)
        with self.assertRaisesRegex(Exception, "batch 1/1 failed after 2 attempts") as caught:
            embed_drafts_in_batches(
                [make_draft(4)],
                model,
                batch_size=1,
                max_retries=1,
                retry_delay_seconds=0,
                sleep=lambda _delay: None,
            )
        self.assertEqual(caught.exception.failed_items[0]["source_file"], "test.pdf")
        self.assertEqual(caught.exception.failed_items[0]["page"], 4)
        self.assertEqual(caught.exception.failed_items[0]["chunk_index"], 4)

    def test_rejects_incompatible_model_dimension(self):
        with self.assertRaises(EmbeddingError):
            embed_drafts_in_batches(
                [make_draft()],
                FakeEmbeddingModel(dimension=768),
                batch_size=1,
                max_retries=0,
                retry_delay_seconds=0,
            )

    def test_cosine_search_compiles_to_pgvector_distance_operator(self):
        distance = ResearchChunk.embedding.cosine_distance([0.1] * 384)
        statement = select(ResearchChunk.id).order_by(distance.asc(), ResearchChunk.id.asc()).limit(5)
        compiled = str(statement.compile(dialect=postgresql.dialect()))
        self.assertIn("<=>", compiled)
        self.assertIn("ORDER BY", compiled)


if __name__ == "__main__":
    unittest.main()
