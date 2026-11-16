"""PDF extraction, deterministic chunking, retryable embeddings, and safe corpus replacement."""

from __future__ import annotations

import hashlib
import re
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Sequence

import pdfplumber
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.models.retrieval import (
    RetrievalEmbeddingProfile,
    RetrievalIngestionRun,
    ResearchChunk,
    ResearchChunkTopic,
)
from backend.app.services.embedding_service import (
    EmbeddingError,
    EmbeddingModel,
    EmbeddingModelInfo,
    get_embedding_model,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_PAPERS_DIR = PROJECT_ROOT / "data" / "papers"
EXPECTED_DIMENSION = 384
CHUNK_WORDS = 160
CHUNK_OVERLAP_WORDS = 30


@dataclass(frozen=True)
class DocumentInfo:
    source_key: str
    title: str
    default_topics: tuple[str, ...]


@dataclass(frozen=True)
class ChunkDraft:
    id: str
    source_key: str
    source_file: str
    source_sha256: str
    document_title: str
    section: str
    page_start: int
    page_end: int
    chunk_index: int
    chunk_text: str
    topics: tuple[str, ...]


DOCUMENT_MANIFEST = {
    "9789240084278-eng.pdf": DocumentInfo(
        "who_mhgap_2023",
        "Mental Health Gap Action Programme (mhGAP) guideline for mental, neurological and substance use disorders",
        ("addiction-treatment", "alcohol", "opioids", "cannabis", "stimulants", "psychosocial-interventions"),
    ),
    "CD015673.pdf": DocumentInfo(
        "cochrane_cd015673_2025",
        "Combined pharmacological and psychosocial interventions for alcohol use disorder",
        ("addiction-treatment", "alcohol", "pharmacotherapy", "psychosocial-interventions"),
    ),
    "podat-3rdEd-508.pdf": DocumentInfo(
        "nida_podat_3rd_2018",
        "Principles of Drug Addiction Treatment: A Research-Based Guide (Third Edition; revised 2018)",
        ("addiction-treatment", "treatment-retention", "psychosocial-interventions", "pharmacotherapy"),
    ),
}

TOPIC_KEYWORDS = {
    "alcohol": ("alcohol", "drinking", "drinkers", "ethanol"),
    "opioids": ("opioid", "opioids", "opiate", "methadone", "buprenorphine", "fentanyl"),
    "cannabis": ("cannabis", "marijuana", "tetrahydrocannabinol", " thc "),
    "stimulants": ("stimulant", "methamphetamine", "cocaine", "amphetamine"),
    "behavioral-addictions": ("gambling", "gaming disorder", "internet gaming"),
    "pharmacotherapy": ("pharmacolog", "medication", "medications", "naltrexone", "acamprosate"),
    "psychosocial-interventions": ("psychosocial", "cognitive behavioral", "motivational interviewing", "counseling"),
    "withdrawal": ("withdrawal", "detoxification", "detox ", "abstinence syndrome"),
    "treatment-retention": ("retention", "treatment duration", "remain in treatment", "continuity of care"),
    "overdose-prevention": ("overdose", "naloxone", "harm reduction", "mortality"),
    "prevention": ("prevention", "preventing", "prevent "),
}


class CorpusIngestionError(RuntimeError):
    pass


class EmbeddingProfileMismatch(CorpusIngestionError):
    pass


class EmbeddingBatchFailure(CorpusIngestionError):
    def __init__(self, message: str, failed_items: list[dict]):
        super().__init__(message)
        self.failed_items = failed_items


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _is_heading(line: str) -> bool:
    line = line.strip()
    if len(line) < 4 or len(line) > 150 or line.isdigit():
        return False
    if re.match(r"^(chapter|section|part)\s+\w+", line, re.IGNORECASE):
        return True
    if re.match(r"^\d+(?:\.\d+){0,4}[.)]?\s+\S", line):
        return True
    letters = [char for char in line if char.isalpha()]
    if len(letters) >= 4 and line.upper() == line:
        return True
    return len(line.split()) <= 12 and not line.endswith(('.', ';', ',')) and line.istitle()


def _infer_topics(text: str, default_topics: Sequence[str]) -> tuple[str, ...]:
    lowered = f" {text.lower()} "
    tags = {tag for tag, keywords in TOPIC_KEYWORDS.items() if any(word in lowered for word in keywords)}
    if not tags:
        tags.update(default_topics)
    else:
        tags.add("addiction-treatment")
    return tuple(sorted(tags))


def _split_page_sections(lines: Sequence[str], prior_section: str) -> list[tuple[str, list[str]]]:
    """Keep each page passage attached to the nearest heading seen above it."""
    sections: list[tuple[str, list[str]]] = []
    current_section = prior_section
    current_lines: list[str] = []
    for line in lines:
        if _is_heading(line):
            if current_lines:
                sections.append((current_section, current_lines))
            current_section = line[:512]
            current_lines = [line]
        else:
            current_lines.append(line)
    if current_lines:
        sections.append((current_section, current_lines))
    return sections


def _split_words(text: str, max_words: int, overlap_words: int) -> list[str]:
    words = text.split()
    if not words:
        return []
    chunks = []
    stride = max(1, max_words - overlap_words)
    for start in range(0, len(words), stride):
        selected = words[start : start + max_words]
        if not selected:
            break
        chunks.append(" ".join(selected))
        if start + max_words >= len(words):
            break
    return chunks


def extract_pdf_chunks(papers_dir: Path | str = DEFAULT_PAPERS_DIR) -> list[ChunkDraft]:
    """Extract page-numbered passages from every PDF in the configured corpus directory."""
    directory = Path(papers_dir)
    pdf_paths = sorted(directory.glob("*.pdf"), key=lambda path: path.name.casefold())
    if not pdf_paths:
        raise CorpusIngestionError(f"No PDF files found in corpus directory: {directory}")

    drafts: list[ChunkDraft] = []
    for path in pdf_paths:
        manifest = DOCUMENT_MANIFEST.get(path.name)
        if manifest is None:
            source_key = re.sub(r"[^a-z0-9]+", "_", path.stem.lower()).strip("_")[:100]
            manifest = DocumentInfo(source_key, path.stem.replace("_", " "), ("addiction-treatment",))
        file_hash = _sha256_file(path)
        try:
            with pdfplumber.open(path) as pdf:
                prior_section = manifest.title
                local_index = 0
                for page_number, page in enumerate(pdf.pages, start=1):
                    raw_text = page.extract_text() or ""
                    lines = [re.sub(r"\s+", " ", line).strip() for line in raw_text.splitlines()]
                    lines = [line for line in lines if line and not re.fullmatch(r"\d+", line)]
                    if not lines:
                        continue

                    page_sections = _split_page_sections(lines, prior_section)
                    for section, section_lines in page_sections:
                        page_text = " ".join(section_lines)
                        for chunk_text in _split_words(page_text, CHUNK_WORDS, CHUNK_OVERLAP_WORDS):
                            chunk_id = str(
                                uuid.uuid5(
                                    uuid.NAMESPACE_URL,
                                    f"{manifest.source_key}:{file_hash}:{page_number}:{local_index}",
                                )
                            )
                            topics = _infer_topics(f"{section} {chunk_text}", manifest.default_topics)
                            drafts.append(
                                ChunkDraft(
                                    id=chunk_id,
                                    source_key=manifest.source_key,
                                    source_file=path.name,
                                    source_sha256=file_hash,
                                    document_title=manifest.title,
                                    section=section,
                                    page_start=page_number,
                                    page_end=page_number,
                                    chunk_index=local_index,
                                    chunk_text=chunk_text,
                                    topics=topics,
                                )
                            )
                            local_index += 1
                    prior_section = page_sections[-1][0]
        except Exception as exc:
            raise CorpusIngestionError(f"Failed to extract text from {path.name}: {exc}") from exc

    if not drafts:
        raise CorpusIngestionError(f"PDFs in {directory} produced no extractable text chunks")
    return drafts


def _validate_vector(vector, dimension: int) -> list[float]:
    try:
        values = [float(value) for value in vector]
    except (TypeError, ValueError) as exc:
        raise EmbeddingError(f"Embedding provider returned a non-numeric vector: {exc}") from exc
    if len(values) != dimension:
        raise EmbeddingError(f"Embedding provider returned dimension {len(values)}; expected {dimension}")
    if any(value != value or value in (float("inf"), float("-inf")) for value in values):
        raise EmbeddingError("Embedding provider returned NaN or infinite vector values")
    if not any(value != 0.0 for value in values):
        raise EmbeddingError("Embedding provider returned a zero vector, which has undefined cosine distance")
    return values


def embed_drafts_in_batches(
    drafts: Sequence[ChunkDraft],
    model: EmbeddingModel,
    *,
    batch_size: int,
    max_retries: int,
    retry_delay_seconds: float,
    sleep: Callable[[float], None] = time.sleep,
) -> list[list[float]]:
    """Encode chunks in bounded batches with exponential retry and actionable failures."""
    if batch_size < 1 or max_retries < 0:
        raise ValueError("batch_size must be >= 1 and max_retries must be >= 0")
    if model.info.dimension != EXPECTED_DIMENSION:
        raise EmbeddingError(
            f"Model dimension {model.info.dimension} is incompatible with the {EXPECTED_DIMENSION}-dimension database column"
        )

    all_vectors: list[list[float]] = []
    total_batches = (len(drafts) + batch_size - 1) // batch_size
    for batch_number, start in enumerate(range(0, len(drafts), batch_size), start=1):
        batch = drafts[start : start + batch_size]
        last_error: Exception | None = None
        for attempt in range(max_retries + 1):
            try:
                raw_vectors = model.embed([chunk.chunk_text for chunk in batch])
                if len(raw_vectors) != len(batch):
                    raise EmbeddingError(
                        f"Embedding provider returned {len(raw_vectors)} vectors for {len(batch)} chunks"
                    )
                vectors = [_validate_vector(vector, model.info.dimension) for vector in raw_vectors]
                all_vectors.extend(vectors)
                break
            except EmbeddingError as exc:
                refs = [
                    {
                        "chunk_id": chunk.id,
                        "source_file": chunk.source_file,
                        "page": chunk.page_start,
                        "chunk_index": chunk.chunk_index,
                    }
                    for chunk in batch
                ]
                raise EmbeddingBatchFailure(
                    f"Embedding batch {batch_number}/{total_batches} returned invalid vectors: {exc}",
                    refs,
                ) from exc
            except Exception as exc:
                last_error = exc
                if attempt < max_retries:
                    sleep(min(retry_delay_seconds * (2**attempt), 30.0))
        else:
            refs = [
                {
                    "chunk_id": chunk.id,
                    "source_file": chunk.source_file,
                    "page": chunk.page_start,
                    "chunk_index": chunk.chunk_index,
                }
                for chunk in batch
            ]
            raise EmbeddingBatchFailure(
                f"Embedding batch {batch_number}/{total_batches} failed after {max_retries + 1} attempts: {last_error}",
                refs,
            )
    return all_vectors


def _profile_values(info: EmbeddingModelInfo) -> dict:
    if info.dimension != EXPECTED_DIMENSION:
        raise EmbeddingError(
            f"Embedding dimension {info.dimension} cannot be stored; this schema uses vector({EXPECTED_DIMENSION})"
        )
    return {
        "provider": info.provider,
        "model_name": info.model_name,
        "model_version": info.model_version,
        "embedding_dimension": info.dimension,
        "library_version": info.library_version,
    }


def _same_profile(profile: RetrievalEmbeddingProfile, info: EmbeddingModelInfo) -> bool:
    desired = _profile_values(info)
    return all(getattr(profile, key) == value for key, value in desired.items())


def _assert_profile_change_is_safe(db: Session, info: EmbeddingModelInfo, rebuild: bool) -> None:
    profile = db.get(RetrievalEmbeddingProfile, 1)
    chunk_count = db.scalar(select(func.count()).select_from(ResearchChunk)) or 0
    if profile is None and chunk_count:
        if not rebuild:
            raise EmbeddingProfileMismatch(
                "Chunks exist without a registered embedding profile. Re-run ingestion with --rebuild to replace them safely."
            )
        return
    if profile is None or _same_profile(profile, info):
        return
    if chunk_count and not rebuild:
        raise EmbeddingProfileMismatch(
            "The configured embedding model/version differs from the indexed corpus. "
            "Use the original model settings or explicitly re-embed with --rebuild."
        )


def _mark_run_failed(db: Session, run_id: str, message: str, failed_items: list[dict] | None = None) -> None:
    run = db.get(RetrievalIngestionRun, run_id)
    if run is None:
        return
    run.status = "failed"
    run.error_summary = message[:4000]
    run.failed_items = failed_items or []
    run.failed_chunks = len(run.failed_items)
    run.completed_at = datetime.now(timezone.utc)
    db.commit()


def ingest_corpus(
    db: Session,
    papers_dir: Path | str = DEFAULT_PAPERS_DIR,
    *,
    model: EmbeddingModel | None = None,
    batch_size: int | None = None,
    max_retries: int | None = None,
    retry_delay_seconds: float | None = None,
    rebuild: bool = False,
    sleep: Callable[[float], None] = time.sleep,
) -> RetrievalIngestionRun:
    """Embed the complete PDF corpus, then atomically replace the indexed chunks."""
    papers_dir = papers_dir or DEFAULT_PAPERS_DIR
    if db.get_bind().dialect.name != "postgresql":
        raise CorpusIngestionError(
            "Corpus embedding requires PostgreSQL with pgvector. Configure PostgreSQL and apply Alembic migrations first."
        )
    model = model or get_embedding_model()
    _profile_values(model.info)
    _assert_profile_change_is_safe(db, model.info, rebuild)

    drafts = extract_pdf_chunks(papers_dir)
    chosen_batch_size = settings.EMBEDDING_BATCH_SIZE if batch_size is None else batch_size
    chosen_retries = settings.EMBEDDING_MAX_RETRIES if max_retries is None else max_retries
    chosen_delay = (
        settings.EMBEDDING_RETRY_DELAY_SECONDS
        if retry_delay_seconds is None
        else retry_delay_seconds
    )
    if chosen_batch_size < 1 or chosen_retries < 0 or chosen_delay < 0:
        raise ValueError("batch_size must be positive; retries and retry delay cannot be negative")
    run = RetrievalIngestionRun(
        **_profile_values(model.info),
        status="running",
        batch_size=chosen_batch_size,
        source_files=[
            {"source_file": path.name, "sha256": _sha256_file(path)}
            for path in sorted(Path(papers_dir).glob("*.pdf"), key=lambda value: value.name.casefold())
        ],
        total_chunks=len(drafts),
    )
    db.add(run)
    db.commit()
    run_id = run.id

    try:
        vectors = embed_drafts_in_batches(
            drafts,
            model,
            batch_size=chosen_batch_size,
            max_retries=chosen_retries,
            retry_delay_seconds=chosen_delay,
            sleep=sleep,
        )
    except EmbeddingBatchFailure as exc:
        _mark_run_failed(db, run_id, str(exc), exc.failed_items)
        raise
    except Exception as exc:
        _mark_run_failed(db, run_id, str(exc))
        raise

    try:
        profile = db.get(RetrievalEmbeddingProfile, 1)
        if profile is None:
            profile = RetrievalEmbeddingProfile(id=1, **_profile_values(model.info))
            db.add(profile)
            db.flush()
        else:
            for key, value in _profile_values(model.info).items():
                setattr(profile, key, value)
            db.flush()

        # Existing chunks remain intact until every PDF and embedding batch has succeeded.
        db.execute(delete(ResearchChunkTopic))
        db.execute(delete(ResearchChunk))
        for draft, vector in zip(drafts, vectors):
            chunk = ResearchChunk(
                id=draft.id,
                source_key=draft.source_key,
                source_file=draft.source_file,
                source_sha256=draft.source_sha256,
                document_title=draft.document_title,
                section=draft.section,
                page_start=draft.page_start,
                page_end=draft.page_end,
                chunk_index=draft.chunk_index,
                chunk_text=draft.chunk_text,
                embedding=vector,
                embedding_dimension=model.info.dimension,
                embedding_model_name=model.info.model_name,
                embedding_model_version=model.info.model_version,
                embedding_library_version=model.info.library_version,
                ingestion_run_id=run_id,
                topic_links=[ResearchChunkTopic(topic=topic) for topic in draft.topics],
            )
            db.add(chunk)
        run = db.get(RetrievalIngestionRun, run_id)
        run.status = "completed"
        run.embedded_chunks = len(vectors)
        run.failed_chunks = 0
        run.failed_items = []
        run.error_summary = None
        run.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(run)
        return run
    except Exception as exc:
        db.rollback()
        _mark_run_failed(db, run_id, f"Database transaction failed; previous corpus remains unchanged: {exc}")
        raise CorpusIngestionError(
            f"Could not commit the new corpus; the previous index was preserved: {exc}"
        ) from exc
