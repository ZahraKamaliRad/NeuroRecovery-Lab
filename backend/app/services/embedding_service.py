"""Configurable embedding interface and the default Sentence Transformers provider."""

from __future__ import annotations

import importlib.metadata
import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Protocol, Sequence

from backend.app.config import settings


class EmbeddingError(RuntimeError):
    """Base error for model loading, version resolution, and encoding failures."""


class EmbeddingConfigurationError(EmbeddingError):
    """The configured model cannot safely serve this fixed-dimension corpus."""


@dataclass(frozen=True)
class EmbeddingModelInfo:
    provider: str
    model_name: str
    model_version: str
    dimension: int
    library_version: str


class EmbeddingModel(Protocol):
    info: EmbeddingModelInfo

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        """Return one finite vector for each input string."""


def _find_resolved_revision(model, requested_revision: str) -> str:
    candidates = []
    try:
        first_module = model._first_module()
        auto_model = getattr(first_module, "auto_model", None)
        config = getattr(auto_model, "config", None)
        candidates.append(getattr(config, "_commit_hash", None))
    except Exception:
        pass

    try:
        tokenizer = getattr(model, "tokenizer", None)
        candidates.append(getattr(tokenizer, "init_kwargs", {}).get("_commit_hash"))
        name_or_path = getattr(tokenizer, "name_or_path", "")
        match = re.search(r"[/\\]snapshots[/\\]([0-9a-f]{7,64})(?:[/\\]|$)", name_or_path)
        candidates.append(match.group(1) if match else None)
    except Exception:
        pass

    for candidate in candidates:
        if isinstance(candidate, str) and re.fullmatch(r"[0-9a-fA-F]{7,64}", candidate):
            return candidate.lower()

    if re.fullmatch(r"[0-9a-fA-F]{7,64}", requested_revision):
        return requested_revision.lower()

    raise EmbeddingConfigurationError(
        "Could not resolve the model revision to an immutable commit. Set "
        "EMBEDDING_MODEL_REVISION to a Hugging Face commit hash and retry."
    )


class SentenceTransformerEmbedding:
    """Sentence Transformers adapter; model loads lazily when first requested."""

    def __init__(self):
        if settings.EMBEDDING_DIMENSION != 384:
            raise EmbeddingConfigurationError(
                "This schema uses vector(384). Set EMBEDDING_DIMENSION=384 or create a matching migration before selecting another dimension."
            )
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise EmbeddingConfigurationError(
                "sentence-transformers is not installed. Install backend/requirements.txt "
                "before embedding or searching the corpus."
            ) from exc

        try:
            model = SentenceTransformer(
                settings.EMBEDDING_MODEL_NAME,
                revision=settings.EMBEDDING_MODEL_REVISION,
                device=settings.EMBEDDING_DEVICE,
            )
        except Exception as exc:
            raise EmbeddingConfigurationError(
                f"Could not load embedding model '{settings.EMBEDDING_MODEL_NAME}' "
                f"at revision '{settings.EMBEDDING_MODEL_REVISION}': {exc}"
            ) from exc

        dimension = int(model.get_sentence_embedding_dimension() or 0)
        if dimension != settings.EMBEDDING_DIMENSION:
            raise EmbeddingConfigurationError(
                f"Configured vector dimension is {settings.EMBEDDING_DIMENSION}, but "
                f"'{settings.EMBEDDING_MODEL_NAME}' produces {dimension}. "
                "The database column is fixed at 384 dimensions."
            )

        try:
            library_version = importlib.metadata.version("sentence-transformers")
        except importlib.metadata.PackageNotFoundError:
            library_version = "unknown"

        self.info = EmbeddingModelInfo(
            provider=settings.EMBEDDING_PROVIDER,
            model_name=settings.EMBEDDING_MODEL_NAME,
            model_version=_find_resolved_revision(model, settings.EMBEDDING_MODEL_REVISION),
            dimension=dimension,
            library_version=library_version,
        )
        self._model = model

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        try:
            vectors = self._model.encode(
                list(texts),
                batch_size=settings.EMBEDDING_BATCH_SIZE,
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
        except Exception as exc:
            raise EmbeddingError(f"Embedding provider failed to encode {len(texts)} text(s): {exc}") from exc
        return [[float(value) for value in vector] for vector in vectors]


@lru_cache(maxsize=1)
def get_embedding_model() -> EmbeddingModel:
    provider = settings.EMBEDDING_PROVIDER.strip().lower()
    if provider != "sentence-transformers":
        raise EmbeddingConfigurationError(
            f"Unsupported EMBEDDING_PROVIDER '{settings.EMBEDDING_PROVIDER}'. "
            "Implement an EmbeddingModel adapter and register it here."
        )
    return SentenceTransformerEmbedding()
