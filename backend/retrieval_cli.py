"""Small command-line interface for embedding PDFs and inspecting retrieval without an LLM."""

import argparse
import sys

from backend.app.database import SessionLocal
from backend.app.services.embedding_service import EmbeddingError
from backend.app.services.ingestion_service import (
    CorpusIngestionError,
    EmbeddingBatchFailure,
    ingest_corpus,
)
from backend.app.services.retrieval_service import RetrievalServiceError, search_research_chunks


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Embed and search the NeuroRecovery PDF corpus.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    embed_parser = subparsers.add_parser("embed", help="Extract PDFs and store their embeddings in pgvector")
    embed_parser.add_argument("--papers-dir", help="PDF directory (defaults to repository data/papers)")
    embed_parser.add_argument("--batch-size", type=int, help="Override EMBEDDING_BATCH_SIZE")
    embed_parser.add_argument("--max-retries", type=int, help="Retries after the first failed batch attempt")
    embed_parser.add_argument(
        "--rebuild",
        action="store_true",
        help="Explicitly replace the existing index if the embedding profile changed",
    )

    query_parser = subparsers.add_parser("query", help="Search indexed passages without generating an answer")
    query_parser.add_argument("query", help="English research question")
    query_parser.add_argument("--top-k", type=int, default=None)
    query_parser.add_argument("--topic", action="append", default=[], help="Optional topic filter; repeatable")
    return parser


def _run_embed(args) -> int:
    from pathlib import Path

    with SessionLocal() as db:
        result = ingest_corpus(
            db,
            papers_dir=Path(args.papers_dir) if args.papers_dir else None,
            batch_size=args.batch_size,
            max_retries=args.max_retries,
            rebuild=args.rebuild,
        )
    print(f"Ingestion status: {result.status}")
    print(f"Run ID: {result.id}")
    print(f"Documents: {len(result.source_files)} · Chunks embedded: {result.embedded_chunks}")
    print(f"Model: {result.model_name} @ {result.model_version} · dimension={result.embedding_dimension}")
    return 0


def _run_query(args) -> int:
    from backend.app.config import settings

    top_k = settings.RETRIEVAL_DEFAULT_TOP_K if args.top_k is None else args.top_k
    if not 1 <= top_k <= settings.RETRIEVAL_MAX_TOP_K:
        raise ValueError(
            f"--top-k must be between 1 and {settings.RETRIEVAL_MAX_TOP_K}"
        )
    with SessionLocal() as db:
        response = search_research_chunks(
            db,
            query=args.query,
            top_k=top_k,
            topics=args.topic,
        )

    print(
        f"Model: {response.retrieval_settings.model_name} @ {response.retrieval_settings.model_version}"
    )
    print(
        f"Exact cosine scan · top_k={top_k} · topic filters="
        f"{', '.join(response.retrieval_settings.topics) or 'none'}"
    )
    for rank, result in enumerate(response.results, start=1):
        page = (
            str(result.page_start)
            if result.page_start == result.page_end
            else f"{result.page_start}-{result.page_end}"
        )
        print(
            f"\n[{rank}] {result.document_title}\n"
            f"    {result.source_file} · {result.section} · PDF page {page}\n"
            f"    chunk={result.chunk_id} · similarity={result.similarity:.4f} · "
            f"cosine_distance={result.cosine_distance:.4f}\n"
            f"    topics={', '.join(result.topics)}\n"
            f"    {result.chunk_text}"
        )
    print(f"\n{response.score_interpretation}")
    return 0


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return _run_embed(args) if args.command == "embed" else _run_query(args)
    except (CorpusIngestionError, EmbeddingError, RetrievalServiceError, EmbeddingBatchFailure) as exc:
        print(f"Retrieval CLI error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"Unexpected retrieval CLI error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
