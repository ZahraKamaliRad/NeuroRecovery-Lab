"""Evidence-aware educational answer orchestration and citation validation."""

from __future__ import annotations

import re

from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.prompts.answer_prompts import build_prompts
from backend.app.schemas.assistant import (
    AnswerClaim,
    AnswerConflict,
    AnswerMode,
    AnswerSource,
    AssistantAnswerRequest,
    AssistantAnswerResponse,
    ModelAnswerPayload,
)
from backend.app.services.llm_provider import LLMProvider, get_llm_provider
from backend.app.services.retrieval_service import search_research_chunks


URGENT_MESSAGE = (
    "Urgent safety notice: this educational system cannot assess emergencies. "
    "If someone may be in immediate danger, contact local emergency services or a qualified clinician now."
)
URGENT_PATTERN = re.compile(
    r"\b(suicid(?:e|al)|self[- ]harm|overdose|unconscious|not breathing|breathing trouble|"
    r"seizure|severe withdrawal|immediate danger|suicidal intent)\b",
    re.IGNORECASE,
)
NO_EVIDENCE_LIMITATION = (
    "No research passages matched this question and its filters. The corpus does not support an evidence-based answer here."
)
INDIVIDUALIZED_DECISION_PATTERN = re.compile(
    r"(?:\bwhat diagnosis (?:does|fits|should)\b|\bdiagnos(?:e|is) (?:this|the) patient\b|"
    r"\bshould (?:i|we|they|this patient|the patient)\b.{0,100}\b(?:take|start|stop|change|receive|use)\b|"
    r"\b(?:what|which) (?:medication|drug|dose|dosage|treatment|therapy)\b.{0,100}\b(?:for me|for this patient|should (?:i|they|the patient))\b|"
    r"\bprescribe\b.{0,60}\b(?:for me|for (?:this|the) patient)\b|"
    r"\b(?:choose|select)\b.{0,80}\b(?:treatment|medication|therapy)\b.{0,60}\b(?:patient|case)\b|"
    r"\btreatment plan\b.{0,60}\b(?:for me|for (?:this|the) patient)\b)",
    re.IGNORECASE,
)
INDIVIDUALIZED_DIRECTIVE_PATTERN = re.compile(
    r"\b(?:you|this patient|the patient)\b.{0,80}\b(?:should|must|needs to)\b.{0,40}\b"
    r"(?:take|start|stop|switch|increase|decrease|receive|use|begin|be prescribed)\b|"
    r"\b(?:take|start|stop|prescribe|increase|decrease)\s+\d+(?:\.\d+)?\s*(?:mg|mcg|μg|ml|mL|g)\b",
    re.IGNORECASE,
)
INDIVIDUALIZED_LIMITATION = (
    "I can't diagnose, prescribe medication, or select individualized treatment. "
    "I can support educational review of published research approaches and their limitations for qualified clinical interpretation."
)


class AnswerServiceError(RuntimeError):
    def __init__(self, code: str, message: str, status_code: int):
        super().__init__(message)
        self.code = code
        self.status_code = status_code


def _as_sources(retrieval) -> list[AnswerSource]:
    return [
        AnswerSource(
            citation_id=item.citation_id or f"CIT-{item.chunk_id}",
            chunk_id=item.chunk_id,
            source_key=item.source_key,
            source_file=item.source_file,
            source_url=item.source_url or f"{settings.API_PREFIX}/retrieval/sources/{item.source_file}",
            document_title=item.document_title,
            section=item.section,
            page_start=item.page_start,
            page_end=item.page_end,
            chunk_text=item.chunk_text,
            similarity=item.similarity,
            cosine_distance=item.cosine_distance,
        )
        for item in retrieval.results
    ]


def _safety_limited_response(*, mode, query, model, sources, retrieval, urgent, has_case):
    return AssistantAnswerResponse(
        mode=mode,
        query=query,
        model=model,
        general_knowledge_answer=INDIVIDUALIZED_LIMITATION if mode in (AnswerMode.GENERAL_KNOWLEDGE, AnswerMode.BOTH) else None,
        research_evidence_answer=INDIVIDUALIZED_LIMITATION if mode in (AnswerMode.RAG, AnswerMode.BOTH) else None,
        sources=sources,
        retrieval_settings=retrieval.retrieval_settings if retrieval else None,
        limitation=INDIVIDUALIZED_LIMITATION,
        synthetic_patient_context_included=has_case,
        urgent_escalation_message=URGENT_MESSAGE if urgent else None,
    )


def answer_question(
    db: Session,
    request: AssistantAnswerRequest,
    *,
    provider: LLMProvider | None = None,
) -> AssistantAnswerResponse:
    mode = request.mode
    retrieval = None
    sources: list[AnswerSource] = []
    if mode in (AnswerMode.RAG, AnswerMode.BOTH):
        try:
            retrieval = search_research_chunks(
                db,
                query=request.query,
                top_k=request.top_k,
                topics=request.topics,
            )
        except Exception as exc:
            from backend.app.services.retrieval_service import RetrievalServiceError
            from backend.app.services.embedding_service import EmbeddingError

            if isinstance(exc, RetrievalServiceError):
                raise AnswerServiceError(exc.code, str(exc), exc.status_code) from exc
            if isinstance(exc, EmbeddingError):
                raise AnswerServiceError("QUERY_EMBEDDING_FAILED", str(exc), 503) from exc
            raise
        sources = _as_sources(retrieval)
        current_ids = [source.chunk_id for source in sources]
        if request.expected_chunk_ids is not None and request.expected_chunk_ids != current_ids:
            raise AnswerServiceError(
                "RETRIEVAL_CHANGED",
                "The retrieved passages changed before answer generation. Review the refreshed Evidence Inspector and submit again.",
                409,
            )

    urgent_context = " ".join((request.query, request.synthetic_patient_context or ""))
    is_urgent = bool(URGENT_PATTERN.search(urgent_context))

    if INDIVIDUALIZED_DECISION_PATTERN.search(request.query):
        return _safety_limited_response(
            mode=mode, query=request.query, model=settings.DEEPSEEK_MODEL, sources=sources,
            retrieval=retrieval, urgent=is_urgent, has_case=bool(request.synthetic_patient_context),
        )

    if mode == AnswerMode.RAG and not sources:
        return AssistantAnswerResponse(
            mode=mode,
            query=request.query,
            model=settings.DEEPSEEK_MODEL,
            research_evidence_answer=NO_EVIDENCE_LIMITATION,
            limitation=NO_EVIDENCE_LIMITATION,
            retrieval_settings=retrieval.retrieval_settings,
            urgent_escalation_message=URGENT_MESSAGE if is_urgent else None,
            synthetic_patient_context_included=bool(request.synthetic_patient_context),
        )

    provider = provider or get_llm_provider()
    safe_sources = [source.model_dump() for source in sources]
    system_prompt, user_prompt = build_prompts(
        mode=mode.value,
        query=request.query,
        sources=safe_sources,
        synthetic_patient_context=request.synthetic_patient_context,
    )
    try:
        model_data = provider.complete_json(system_prompt=system_prompt, user_prompt=user_prompt)
        parsed = ModelAnswerPayload.model_validate(model_data)
    except AnswerServiceError:
        raise
    except Exception as exc:
        from backend.app.services.llm_provider import LLMProviderError

        if isinstance(exc, LLMProviderError):
            raise AnswerServiceError(exc.code, str(exc), exc.status_code) from exc
        raise AnswerServiceError("INVALID_MODEL_ANSWER", "The answer provider returned data that did not match the response schema.", 502) from exc

    generated_text = "\n".join(
        [parsed.general_knowledge_answer or "", parsed.research_evidence_answer or ""]
        + [claim.text for claim in parsed.claims]
    )
    if INDIVIDUALIZED_DIRECTIVE_PATTERN.search(generated_text):
        return _safety_limited_response(
            mode=mode, query=request.query, model=provider.model, sources=sources,
            retrieval=retrieval, urgent=is_urgent or parsed.urgent_safety_flag,
            has_case=bool(request.synthetic_patient_context),
        )

    allowed_ids = {source.citation_id for source in sources}
    claims: list[AnswerClaim] = []
    unsupported = list(parsed.unsupported_claims)
    for claim in parsed.claims:
        citation_ids = sorted(set(claim.citation_ids) & allowed_ids)
        if mode == AnswerMode.GENERAL_KNOWLEDGE and claim.basis == "research_finding":
            unsupported.append(claim.text)
            continue
        if mode == AnswerMode.RAG and claim.basis == "general_knowledge":
            unsupported.append(claim.text)
            continue
        if claim.basis == "research_finding" and not citation_ids:
            status = "unsupported"
            unsupported.append(claim.text)
        elif claim.basis == "hypothetical_patient_fact":
            citation_ids = []
            status = "hypothetical"
        elif claim.basis == "general_knowledge":
            citation_ids = []
            status = "not_corpus_verified"
        else:
            status = claim.evidence_status
        claims.append(AnswerClaim(
            text=claim.text,
            basis=claim.basis,
            citation_ids=citation_ids,
            evidence_status=status,
        ))

    conflicts = []
    for conflict in parsed.conflicting_evidence:
        valid_ids = sorted(set(conflict.citation_ids) & allowed_ids)
        if len(valid_ids) >= 2:
            conflicts.append(AnswerConflict(description=conflict.description, citation_ids=valid_ids))
        else:
            unsupported.append(conflict.description)

    # Build the corpus-grounded prose from validated claims so unsupported model prose cannot
    # silently bypass claim-level citation checks.
    supported_research_claims = [
        claim for claim in claims
        if claim.basis == "research_finding" and claim.citation_ids
        and claim.evidence_status in ("supported_by_citation", "partially_supported", "conflicting")
    ]
    research_text = "\n\n".join(
        f"{claim.text} ({', '.join(f'[{cid}]' for cid in claim.citation_ids)})."
        for claim in supported_research_claims
    ) or None

    general_answer = parsed.general_knowledge_answer
    if general_answer:
        # General-knowledge prose is never allowed to imply corpus-backed citations.
        general_answer = re.sub(r"\s*\[?CIT-[A-Za-z0-9_-]+\]?", "", general_answer)
    if mode == AnswerMode.RAG:
        general_answer = None
    elif mode == AnswerMode.GENERAL_KNOWLEDGE:
        research_text = None

    limitation = parsed.limitation
    if mode in (AnswerMode.RAG, AnswerMode.BOTH) and not sources:
        limitation = limitation or NO_EVIDENCE_LIMITATION
        research_text = NO_EVIDENCE_LIMITATION if mode == AnswerMode.RAG else None
    elif mode in (AnswerMode.RAG, AnswerMode.BOTH) and sources and not supported_research_claims:
        limitation = limitation or (
            "Passages were retrieved, but the generated response did not contain a claim that could be safely linked to them. "
            "Review the source text directly in the Evidence Inspector."
        )
        if mode == AnswerMode.RAG:
            research_text = limitation

    return AssistantAnswerResponse(
        mode=mode,
        query=request.query,
        model=provider.model,
        general_knowledge_answer=general_answer,
        research_evidence_answer=research_text,
        claims=claims,
        unsupported_claims=list(dict.fromkeys(unsupported)),
        conflicting_evidence=conflicts,
        sources=sources,
        retrieval_settings=retrieval.retrieval_settings if retrieval else None,
        limitation=limitation,
        synthetic_patient_context_included=bool(request.synthetic_patient_context),
        urgent_escalation_message=(URGENT_MESSAGE if is_urgent or parsed.urgent_safety_flag else None),
    )

