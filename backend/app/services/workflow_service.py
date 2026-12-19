"""LangGraph orchestration for patient-history and research-grounded answers."""

from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from time import perf_counter
from typing import Any, Iterator

from fastapi import HTTPException
from langgraph.graph import END, START, StateGraph
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.prompts.workflow_prompts import build_workflow_prompts
from backend.app.schemas.assistant import AnswerMode
from backend.app.schemas.patient import PatientDossierResponse
from backend.app.schemas.retrieval import RetrievalSearchResponse
from backend.app.schemas.workflow import (
    EvidenceCoverage,
    ExecutionEvent,
    PatientFact,
    PatientFacts,
    RetrievedChunk,
    WorkflowClaim,
    WorkflowConflict,
    WorkflowMode,
    WorkflowModelOutput,
    WorkflowQuestionType,
    WorkflowRequest,
    WorkflowResponse,
    WorkflowSourceMode,
    WorkflowState,
    WorkflowStatus,
)
from backend.app.services.audit_service import record_event as record_audit_event
from backend.app.services.answer_service import INDIVIDUALIZED_DECISION_PATTERN, INDIVIDUALIZED_LIMITATION, URGENT_MESSAGE, URGENT_PATTERN
from backend.app.services.embedding_service import EmbeddingError
from backend.app.services.llm_provider import LLMProvider, LLMProviderError, get_llm_provider
from backend.app.services.patient_service import get_patient_dossier, get_patient_history
from backend.app.services.retrieval_service import RetrievalServiceError, search_research_chunks


PATIENT_ID_PATTERN = re.compile(r"^P-[0-9]{3}$")
PATIENT_CUES = re.compile(r"\b(patient|case|their|her|his|this person|selected case|profile)\b", re.I)
HISTORY_CUES = re.compile(
    r"\b(history|background|diagnos(?:is|ed)|age|substance use|use pattern|previous intervention|"
    r"prior treatment|triggers?|observations?|what happened|case says|dossier|patient record)\b",
    re.I,
)
COMPARISON_CUES = re.compile(r"\b(compare|comparison|versus|\bvs\.?\b|compared with|how does .* relate|in light of)\b", re.I)
RESEARCH_CUES = re.compile(
    r"\b(research|evidence|study|studies|paper|papers|guideline|guidelines|literature|clinical trial|"
    r"therapy|treatment|intervention|recovery|relapse|withdrawal|retention|addiction|substance|opioid|"
    r"alcohol|cannabis|stimulant|gambling|motivational interviewing|cognitive behavioral|cbt|"
    r"contingency management|pharmacotherapy|cochrane|nida|mhgap)\b",
    re.I,
)
UNSUPPORTED_REPLY = (
    "I can help with synthetic case-history lookups and addiction-treatment research education. "
    "This request is outside that scope or needs individualized clinical judgment."
)
NO_EVIDENCE_REPLY = (
    "No retrieved research passages met the configured relevance threshold. "
    "The corpus cannot support a research-grounded answer to this question."
)
MODEL_CALL_LIMIT = 1


def classify_question(query: str) -> WorkflowQuestionType:
    """Deterministic intent routing; no hidden reasoning or extra model call."""
    if INDIVIDUALIZED_DECISION_PATTERN.search(query) or URGENT_PATTERN.search(query):
        return WorkflowQuestionType.UNSUPPORTED_REQUEST
    has_patient = bool(PATIENT_CUES.search(query))
    has_history = bool(HISTORY_CUES.search(query))
    has_comparison = bool(COMPARISON_CUES.search(query))
    has_research = bool(RESEARCH_CUES.search(query))
    if has_patient and has_research:
        return WorkflowQuestionType.COMPARISON
    if has_comparison and (has_patient or has_research):
        return WorkflowQuestionType.COMPARISON
    if has_patient and has_history:
        return WorkflowQuestionType.PATIENT_HISTORY_LOOKUP
    if has_history and not has_patient and not has_research:
        return WorkflowQuestionType.PATIENT_HISTORY_LOOKUP
    if has_research:
        return WorkflowQuestionType.RESEARCH_QUESTION
    return WorkflowQuestionType.UNSUPPORTED_REQUEST


def _event(state: WorkflowState, node: str, reason: str, *, status: str = "completed", **details: Any) -> dict[str, Any]:
    event = ExecutionEvent(
        node=node,
        status=status,
        reason=reason[:300],
        details={"timestamp": datetime.now(timezone.utc).isoformat(), **details},
    )
    return {"trace": [*state.trace, event], "last_node": node}


def _state(value: WorkflowState | dict[str, Any]) -> WorkflowState:
    return value if isinstance(value, WorkflowState) else WorkflowState.model_validate(value)


def _record_workflow_audit(
    db: Session | None,
    state: WorkflowState,
    event_type: str,
    metadata: dict[str, Any],
) -> None:
    if db is None or not state.user_id or not state.session_id:
        return
    record_audit_event(
        db,
        event_type=event_type,
        user_id=state.user_id,
        session_id=state.session_id,
        correlation_id=state.correlation_id,
        metadata=metadata,
    )


def _add_patient_fact(facts: list[PatientFact], patient_id: str, section: str, value: Any, suffix: str) -> None:
    if value is None:
        return
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    text = text.strip()
    if text:
        facts.append(PatientFact(
            citation_id=f"PAT-{patient_id}-{suffix}",
            patient_id=patient_id,
            section=section,
            text=text[:4000],
        ))


def _to_patient_facts(dossier: PatientDossierResponse, history: list[Any]) -> PatientFacts:
    pid = dossier.id
    facts: list[PatientFact] = []
    _add_patient_fact(facts, pid, "Synthetic case identity", f"Synthetic teaching case {pid}; fictional record, not a real patient.", "SYNTHETIC")
    for field, value in (
        ("Age", dossier.age),
        ("Gender", dossier.gender),
        ("Occupation", dossier.occupation),
        ("Primary diagnosis recorded in synthetic case", dossier.primary_diagnosis),
        ("Severity recorded in synthetic case", dossier.overall_severity),
        ("Readiness stage", dossier.readiness_stage),
        ("Brief history", dossier.brief_history),
        ("Synthetic background", dossier.synthetic_background),
        ("Social context", dossier.social_context),
        ("Living situation", dossier.living_situation),
        ("Family history", dossier.family_history),
        ("Legal or employment risk", dossier.legal_or_employment_risk),
    ):
        suffix = re.sub(r"[^A-Z0-9]+", "_", field.upper()).strip("_")
        _add_patient_fact(facts, pid, field, value, f"SUMMARY-{suffix}")
    for substance in dossier.substances:
        _add_patient_fact(
            facts, pid, "Substance or behavior history",
            {
                "type": substance.substance_or_behavior_type,
                "primary": substance.is_primary,
                "pattern": substance.pattern_of_use,
                "frequency": substance.frequency,
                "route": substance.route_of_administration,
                "duration": substance.typical_daily_dose_or_duration,
                "age_of_onset": substance.age_of_onset,
                "years_of_use": substance.years_of_regular_use,
                "tolerance_reported": substance.physical_tolerance_reported,
                "withdrawal_reported": substance.withdrawal_symptoms_description,
            }, f"SUBSTANCE-{substance.id}",
        )
    for trigger in dossier.triggers:
        _add_patient_fact(
            facts, pid, "Synthetic case trigger",
            {"category": trigger.category, "description": trigger.trigger_description, "impact": trigger.impact_level},
            f"TRIGGER-{trigger.id}",
        )
    for intervention in dossier.previous_interventions:
        _add_patient_fact(
            facts, pid, "Synthetic case previous intervention",
            {"type": intervention.intervention_type, "modality": intervention.modality_or_medication,
             "status": intervention.completion_status, "outcome": intervention.reported_outcome},
            f"INTERVENTION-{intervention.id}",
        )
    if dossier.latest_observation:
        observation = dossier.latest_observation
        _add_patient_fact(
            facts, pid, "Synthetic case latest observation",
            {"date": observation.observation_date, "behavior": observation.observed_behavioral_signs,
             "progress": observation.current_progress_notes, "goals": observation.immediate_goals},
            f"OBSERVATION-{observation.id}",
        )
    for event in history:
        _add_patient_fact(
            facts, pid, f"Synthetic history event · {event.event_type}",
            {"date": event.event_date, "title": event.title, "description": event.description,
             "severity": event.severity_level, "source": event.source_of_information},
            f"HISTORY-{event.id}",
        )
    return PatientFacts(
        patient_id=pid,
        display_name=dossier.name,
        is_synthetic=bool(dossier.is_synthetic),
        facts=facts[:100],
    )


def _as_retrieved_chunk(result: Any) -> RetrievedChunk:
    return RetrievedChunk(
        citation_id=result.citation_id or f"CIT-{result.chunk_id}",
        chunk_id=result.chunk_id,
        source_key=result.source_key,
        source_file=result.source_file,
        source_url=result.source_url or f"{settings.API_PREFIX}/retrieval/sources/{result.source_file}",
        document_title=result.document_title,
        section=result.section,
        page_start=result.page_start,
        page_end=result.page_end,
        chunk_text=result.chunk_text,
        topics=result.topics,
        similarity=result.similarity,
        cosine_distance=result.cosine_distance,
    )


def _safe_patient_error(exc: HTTPException) -> str:
    detail = exc.detail
    if isinstance(detail, dict):
        return str(detail.get("message") or "The selected synthetic patient was not found.")
    return "The selected synthetic patient was not found."


def _set_statement_timeout(db: Session) -> None:
    """Bound PostgreSQL work for this transaction; SQLite development mode is unaffected."""
    if db is not None and db.get_bind().dialect.name == "postgresql":
        timeout = f"{settings.WORKFLOW_DB_STATEMENT_TIMEOUT_MS}ms"
        db.execute(text("SELECT set_config('statement_timeout', :timeout, true)"), {"timeout": timeout})


def _build_graph(db: Session, provider: LLMProvider | None = None):
    def validate_question_node(raw_state: WorkflowState | dict[str, Any]) -> dict[str, Any]:
        state = _state(raw_state)
        if not state.query.strip() or len(state.query.strip()) > 2000:
            return {
                **_event(state, "validate_question", "Question failed length validation.", status="failed"),
                "workflow_status": WorkflowStatus.ERROR,
                "error_message": "Question must contain between 3 and 2000 characters.",
            }
        if state.patient_id:
            if not PATIENT_ID_PATTERN.fullmatch(state.patient_id):
                return {
                    **_event(state, "validate_question", "Selected patient ID has an invalid format.", status="failed"),
                    "workflow_status": WorkflowStatus.INVALID_PATIENT,
                    "error_message": "Select a valid synthetic patient ID (P-001 through P-010).",
                }
            try:
                _set_statement_timeout(db)
                dossier = get_patient_dossier(db, state.patient_id)
                if not dossier.is_synthetic:
                    return {
                        **_event(state, "validate_question", "Selected record is not marked synthetic.", status="failed"),
                        "workflow_status": WorkflowStatus.INVALID_PATIENT,
                        "error_message": "Only synthetic teaching cases can be used in this workflow.",
                    }
                history = get_patient_history(db, state.patient_id)
                facts = _to_patient_facts(dossier, history)
            except HTTPException as exc:
                return {
                    **_event(state, "validate_question", "Selected synthetic patient was not found.", status="failed"),
                    "workflow_status": WorkflowStatus.INVALID_PATIENT,
                    "error_message": _safe_patient_error(exc),
                }
            except SQLAlchemyError:
                return {
                    **_event(state, "validate_question", "Synthetic patient database lookup timed out or failed.", status="failed"),
                    "workflow_status": WorkflowStatus.ERROR,
                    "error_message": "The synthetic patient database lookup timed out or failed. Try again later.",
                }
            return {
                **_event(state, "validate_question", "Question validated; selected synthetic case exists.", patient_id=state.patient_id),
                "patient_facts": facts,
            }
        return {**_event(state, "validate_question", "Question validated; no synthetic patient was selected.")}

    def classify_question_node(raw_state: WorkflowState | dict[str, Any]) -> dict[str, Any]:
        state = _state(raw_state)
        classification = classify_question(state.query)
        needs_patient = (
            classification == WorkflowQuestionType.PATIENT_HISTORY_LOOKUP
            or (classification == WorkflowQuestionType.COMPARISON and bool(PATIENT_CUES.search(state.query)))
        )
        reason_map = {
            WorkflowQuestionType.PATIENT_HISTORY_LOOKUP: "Patient or case-history language was detected.",
            WorkflowQuestionType.RESEARCH_QUESTION: "Addiction-treatment research or evidence language was detected.",
            WorkflowQuestionType.COMPARISON: "The question requests a comparison between a case and research, or between sources.",
            WorkflowQuestionType.UNSUPPORTED_REQUEST: "The request is outside corpus/history scope or asks for an unsafe individualized decision.",
        }
        return {
            **_event(state, "classify_question", reason_map[classification], classification=classification.value),
            "question_type": classification,
            "patient_facts_needed": needs_patient,
        }

    def decide_retrieval_node(raw_state: WorkflowState | dict[str, Any]) -> dict[str, Any]:
        state = _state(raw_state)
        is_research_intent = state.question_type in (WorkflowQuestionType.RESEARCH_QUESTION, WorkflowQuestionType.COMPARISON)
        use_retrieval = is_research_intent and state.mode != WorkflowMode.GENERAL_KNOWLEDGE
        if state.question_type == WorkflowQuestionType.PATIENT_HISTORY_LOOKUP:
            use_retrieval = False
            reason = "Patient-history lookups use the selected synthetic case record; corpus retrieval is unnecessary."
        elif state.question_type == WorkflowQuestionType.COMPARISON:
            reason = ("The comparison involves a synthetic case and research; corpus retrieval is enabled." if state.patient_facts_needed and use_retrieval else "The comparison requires corpus evidence." if use_retrieval else "General Knowledge mode disables corpus retrieval for this comparison.")
        elif state.question_type == WorkflowQuestionType.RESEARCH_QUESTION:
            reason = "Research intent requires corpus search in auto/RAG/Both mode." if use_retrieval else "General Knowledge mode disables corpus retrieval."
        else:
            use_retrieval = False
            reason = "Unsupported requests terminate safely without retrieval or model generation."

        if state.patient_facts_needed and state.patient_facts is None and state.question_type != WorkflowQuestionType.UNSUPPORTED_REQUEST:
            return {
                **_event(state, "decide_retrieval", "This question needs patient history, but no valid synthetic patient is selected.", status="failed", retrieval_needed=use_retrieval),
                "retrieval_needed": use_retrieval,
                "retrieval_reason": reason,
                "workflow_status": WorkflowStatus.UNSUPPORTED,
                "error_message": "Select one of the synthetic cases to answer patient-history questions.",
                "question_type": WorkflowQuestionType.UNSUPPORTED_REQUEST,
            }
        patient_needed = state.patient_facts_needed and state.patient_facts is not None
        source_mode = (
            WorkflowSourceMode.BOTH if use_retrieval and (patient_needed or state.mode == WorkflowMode.BOTH)
            else WorkflowSourceMode.PATIENT_HISTORY if patient_needed
            else WorkflowSourceMode.RESEARCH if use_retrieval
            else WorkflowSourceMode.GENERAL_KNOWLEDGE if state.question_type == WorkflowQuestionType.RESEARCH_QUESTION or state.mode == WorkflowMode.GENERAL_KNOWLEDGE
            else WorkflowSourceMode.NONE
        )
        return {
            **_event(state, "decide_retrieval", reason, retrieval_needed=use_retrieval, source_mode=source_mode.value),
            "retrieval_needed": use_retrieval,
            "retrieval_reason": reason,
            "source_mode": source_mode,
        }

    def retrieve_node(raw_state: WorkflowState | dict[str, Any]) -> dict[str, Any]:
        state = _state(raw_state)
        try:
            _set_statement_timeout(db)
            result: RetrievalSearchResponse = search_research_chunks(
                db,
                query=state.query,
                top_k=state.top_k,
                topics=state.topics,
            )
            chunks = [_as_retrieved_chunk(row) for row in result.results]
            if state.expected_chunk_ids is not None and state.expected_chunk_ids != [row.chunk_id for row in chunks]:
                return {
                    **_event(state, "retrieve_research_chunks", "New retrieval differed from the Evidence Inspector results.", status="failed"),
                    "workflow_status": WorkflowStatus.ERROR,
                    "error_message": "Retrieved passages changed since they were displayed; review them and try again.",
                }
            return {
                **_event(state, "retrieve_research_chunks", "pgvector retrieval completed.", result_count=len(chunks), top_k=state.top_k, topics=state.topics),
                "research_evidence": chunks,
                "retrieval_settings": result.retrieval_settings.model_dump(),
            }
        except (RetrievalServiceError, EmbeddingError) as exc:
            return {
                **_event(state, "retrieve_research_chunks", "Research retrieval failed safely.", status="failed", error_code=getattr(exc, "code", type(exc).__name__)),
                "workflow_status": WorkflowStatus.ERROR,
                "error_message": str(exc),
            }
        except SQLAlchemyError:
            return {
                **_event(state, "retrieve_research_chunks", "Research database query timed out or failed.", status="failed", error_code="DATABASE_QUERY_FAILED"),
                "workflow_status": WorkflowStatus.ERROR,
                "error_message": "Research retrieval timed out while querying the database. Try again later.",
            }

    def skip_retrieval_node(raw_state: WorkflowState | dict[str, Any]) -> dict[str, Any]:
        state = _state(raw_state)
        return {
            **_event(state, "retrieve_research_chunks", state.retrieval_reason or "Retrieval decision was false; no corpus query was executed.", status="skipped"),
        }

    def assess_evidence_node(raw_state: WorkflowState | dict[str, Any]) -> dict[str, Any]:
        state = _state(raw_state)
        if not state.retrieval_needed:
            return {
                **_event(state, "assess_evidence", "No retrieval was selected, so research coverage is not applicable.", status="skipped"),
                "evidence_coverage": EvidenceCoverage.NOT_ASSESSED,
                "evidence_assessment": "No corpus search was run for this question type or source mode.",
            }
        if state.workflow_status != WorkflowStatus.COMPLETE:
            return {
                **_event(state, "assess_evidence", "Evidence assessment stopped because retrieval did not complete.", status="skipped"),
                "evidence_coverage": EvidenceCoverage.NONE,
            }
        threshold = settings.WORKFLOW_MIN_RELEVANCE
        relevant = [item for item in state.research_evidence if item.similarity >= threshold]
        max_similarity = max((item.similarity for item in state.research_evidence), default=None)
        if not relevant:
            coverage = EvidenceCoverage.NONE
        elif len(relevant) == 1:
            coverage = EvidenceCoverage.LIMITED
        elif len(relevant) < 4:
            coverage = EvidenceCoverage.PARTIAL
        else:
            coverage = EvidenceCoverage.BROAD
        message = (
            f"{len(relevant)} of {len(state.research_evidence)} retrieved chunks met the configured relevance threshold "
            f"({threshold:.2f}); coverage={coverage.value}. Similarity is a ranking signal, not confidence."
        )
        return {
            **_event(state, "assess_evidence", message, relevant_count=len(relevant), candidate_count=len(state.research_evidence), threshold=threshold, max_similarity=max_similarity),
            "evidence_coverage": coverage,
            "evidence_assessment": message,
            "research_evidence": relevant,
        }

    def generate_answer_node(raw_state: WorkflowState | dict[str, Any]) -> dict[str, Any]:
        state = _state(raw_state)
        if state.workflow_status != WorkflowStatus.COMPLETE:
            return {**_event(state, "generate_answer", "Answer generation skipped because the workflow is already unsupported or has an error.", status="skipped")}
        if state.question_type == WorkflowQuestionType.UNSUPPORTED_REQUEST:
            return {**_event(state, "generate_answer", "Unsupported requests do not reach the model.", status="skipped")}
        if state.retrieval_needed and not state.research_evidence and state.source_mode == WorkflowSourceMode.RESEARCH:
            return {
                **_event(state, "generate_answer", "No relevant passages were found; model generation was skipped to prevent invented evidence.", status="skipped"),
                "limitation": NO_EVIDENCE_REPLY,
            }
        if state.model_call_count >= MODEL_CALL_LIMIT:
            return {
                **_event(state, "generate_answer", "Configured model call limit has been reached.", status="failed"),
                "workflow_status": WorkflowStatus.ERROR,
                "error_message": "Workflow model-call limit reached.",
            }
        active_provider = provider or get_llm_provider()
        patient_facts = state.patient_facts.facts if state.patient_facts_needed and state.patient_facts else []
        system_prompt, user_prompt = build_workflow_prompts(
            query=state.query,
            question_type=state.question_type.value if state.question_type else "unsupported_request",
            source_mode=state.source_mode.value,
            answer_mode=state.mode.value,
            patient_facts=[item.model_dump() for item in patient_facts],
            research_evidence=[item.model_dump() for item in state.research_evidence],
        )
        llm_started = perf_counter()
        _record_workflow_audit(
            db,
            state,
            "llm_request",
            {
                "provider": active_provider.__class__.__name__,
                "model": active_provider.model,
                "timeout_seconds": settings.DEEPSEEK_TIMEOUT_SECONDS,
                "max_tokens": settings.DEEPSEEK_MAX_TOKENS,
            },
        )
        try:
            raw_answer = active_provider.complete_json(system_prompt=system_prompt, user_prompt=user_prompt)
            answer = WorkflowModelOutput.model_validate(raw_answer)
            llm_latency_ms = round((perf_counter() - llm_started) * 1000, 2)
            _record_workflow_audit(
                db,
                state,
                "llm_response",
                {"status": "success", "latency_ms": llm_latency_ms, "response_schema_valid": True},
            )
            unsafe = "\n".join(
                [answer.patient_history_answer or "", answer.research_answer or "", answer.general_knowledge_answer or ""]
                + [claim.text for claim in answer.claims]
            )
            if INDIVIDUALIZED_DECISION_PATTERN.search(unsafe):
                return {
                    **_event(state, "generate_answer", "Model output requested individualized clinical judgment and was replaced with a safe limitation.", status="completed"),
                    "model_call_count": state.model_call_count + 1,
                    "patient_history_answer": None,
                    "research_answer": None,
                    "general_knowledge_answer": INDIVIDUALIZED_LIMITATION,
                    "limitation": INDIVIDUALIZED_LIMITATION,
                    "claims": [],
                }
            return {
                **_event(state, "generate_answer", "Structured answer generated; no chain-of-thought was recorded.", model=active_provider.model),
                "model_call_count": state.model_call_count + 1,
                "patient_history_answer": answer.patient_history_answer,
                "research_answer": answer.research_answer,
                "general_knowledge_answer": answer.general_knowledge_answer,
                "claims": answer.claims,
                "unsupported_claims": answer.unsupported_claims,
                "conflicting_evidence": answer.conflicting_evidence,
                "limitation": answer.limitation,
                "urgent_escalation_message": URGENT_MESSAGE if answer.urgent_safety_flag else None,
            }
        except (LLMProviderError, Exception) as exc:
            error = str(exc) if isinstance(exc, LLMProviderError) else "The model returned an invalid or unavailable response."
            _record_workflow_audit(
                db,
                state,
                "llm_response",
                {
                    "status": "failed",
                    "http_status": getattr(exc, "status_code", None),
                    "latency_ms": round((perf_counter() - llm_started) * 1000, 2),
                    "error_code": getattr(exc, "code", type(exc).__name__),
                    "response_schema_valid": False,
                },
            )
            return {
                **_event(state, "generate_answer", "Model generation failed; no partial answer was returned.", status="failed", error_code=getattr(exc, "code", type(exc).__name__)),
                "model_call_count": state.model_call_count + 1,
                "workflow_status": WorkflowStatus.ERROR,
                "error_message": error,
            }

    def validate_citations_node(raw_state: WorkflowState | dict[str, Any]) -> dict[str, Any]:
        state = _state(raw_state)
        if state.workflow_status != WorkflowStatus.COMPLETE:
            return {**_event(state, "validate_citations", "Citation validation skipped because no valid answer was produced.", status="skipped")}
        allowed_research = {item.citation_id: item for item in state.research_evidence}
        allowed_patient = {
            item.citation_id: item for item in (state.patient_facts.facts if state.patient_facts_needed and state.patient_facts else [])
        }
        claims: list[WorkflowClaim] = []
        unsupported = list(state.unsupported_claims)
        invalid_ids: set[str] = set()
        for claim in state.claims:
            if state.mode == WorkflowMode.RAG and claim.basis == "general_knowledge":
                unsupported.append(claim.text)
                continue
            if state.mode == WorkflowMode.GENERAL_KNOWLEDGE and claim.basis == "published_research":
                unsupported.append(claim.text)
                continue
            if claim.basis == "published_research":
                allowed = allowed_research
                status = claim.support_status
            elif claim.basis == "synthetic_patient_fact":
                allowed = allowed_patient
                status = "hypothetical"
            else:
                allowed = {}
                status = "not_corpus_verified"
            valid_ids = sorted(set(claim.citation_ids) & set(allowed))
            invalid_ids.update(set(claim.citation_ids) - set(allowed))
            if claim.basis in ("published_research", "synthetic_patient_fact") and not valid_ids:
                status = "unsupported"
                unsupported.append(claim.text)
            claims.append(WorkflowClaim(
                text=claim.text,
                basis=claim.basis,
                citation_ids=valid_ids,
                support_status=status,
            ))

        conflicts: list[WorkflowConflict] = []
        for conflict in state.conflicting_evidence:
            ids = sorted(set(conflict.citation_ids) & set(allowed_research))
            invalid_ids.update(set(conflict.citation_ids) - set(allowed_research))
            if len(ids) >= 2:
                conflicts.append(WorkflowConflict(description=conflict.description, citation_ids=ids))
            else:
                unsupported.append(conflict.description)

        # Construct evidence-backed prose only from claims with valid sources.
        patient_answer = "\n\n".join(
            f"{item.text} ({', '.join(f'[{cid}]' for cid in item.citation_ids)})."
            for item in claims if item.basis == "synthetic_patient_fact" and item.citation_ids
        ) or None
        research_answer = "\n\n".join(
            f"{item.text} ({', '.join(f'[{cid}]' for cid in item.citation_ids)})."
            for item in claims
            if item.basis == "published_research" and item.citation_ids
            and item.support_status in ("supported", "partially_supported", "conflicting")
        ) or None
        limitation = state.limitation
        if state.retrieval_needed and not state.research_evidence and state.source_mode in (WorkflowSourceMode.RESEARCH, WorkflowSourceMode.BOTH):
            research_answer = NO_EVIDENCE_REPLY
            unsupported.append(NO_EVIDENCE_REPLY)
        elif state.retrieval_needed and not research_answer and state.source_mode in (WorkflowSourceMode.RESEARCH, WorkflowSourceMode.BOTH):
            limitation = limitation or "Retrieved passages did not support a claim that could be cited. Review the evidence directly."
        if state.patient_facts_needed and not patient_answer and state.patient_facts:
            unsupported.append("The selected synthetic case facts did not support a claim that could be cited.")

        citations: list[RetrievedChunk | PatientFact] = [*state.research_evidence]
        if state.patient_facts_needed and state.patient_facts:
            citations.extend(state.patient_facts.facts)
        return {
            **_event(
                state,
                "validate_citations",
                "Only citation IDs present in the selected patient facts or retrieved chunks were retained.",
                accepted_count=len({cid for item in claims for cid in item.citation_ids}),
                rejected_count=len(invalid_ids),
            ),
            # Never return model prose for evidence-based sections unless it was
            # reconstructed from claims whose citation IDs passed validation.
            "patient_history_answer": patient_answer,
            "research_answer": research_answer,
            "general_knowledge_answer": None if state.mode == WorkflowMode.RAG else state.general_knowledge_answer,
            "claims": claims,
            "unsupported_claims": list(dict.fromkeys(unsupported)),
            "conflicting_evidence": conflicts,
            "citations": citations,
            "limitation": limitation,
        }

    def finish_unsupported_node(raw_state: WorkflowState | dict[str, Any]) -> dict[str, Any]:
        state = _state(raw_state)
        urgent = bool(URGENT_PATTERN.search(state.query))
        trace = list(state.trace)
        if not any(item.node == "decide_retrieval" for item in trace):
            trace.append(ExecutionEvent(node="decide_retrieval", status="skipped", reason="Unsupported request; retrieval was not selected."))
        if not any(item.node == "retrieve_research_chunks" for item in trace):
            trace.append(ExecutionEvent(node="retrieve_research_chunks", status="skipped", reason="No research tool call is allowed for unsupported requests."))
        if not any(item.node == "generate_answer" for item in trace):
            trace.append(ExecutionEvent(node="generate_answer", status="skipped", reason="Unsupported requests terminate without a model call."))
        if not any(item.node == "assess_evidence" for item in trace):
            trace.append(ExecutionEvent(node="assess_evidence", status="skipped", reason="No evidence was retrieved for this unsupported request."))
        if not any(item.node == "validate_citations" for item in trace):
            trace.append(ExecutionEvent(node="validate_citations", status="skipped", reason="No answer was generated, so citation validation was unnecessary."))
        trace.append(ExecutionEvent(node="finish_unsupported", status="completed", reason="Request terminated safely."))
        return {
            "trace": trace,
            "last_node": "finish_unsupported",
            "workflow_status": WorkflowStatus.UNSUPPORTED,
            "retrieval_needed": False,
            "retrieval_reason": "Unsupported requests do not use research retrieval.",
            "general_knowledge_answer": UNSUPPORTED_REPLY,
            "limitation": state.error_message or UNSUPPORTED_REPLY,
            "urgent_escalation_message": URGENT_MESSAGE if urgent else None,
        }

    def finish_error_node(raw_state: WorkflowState | dict[str, Any]) -> dict[str, Any]:
        state = _state(raw_state)
        trace = list(state.trace)
        skipped_reasons = {
            "classify_question": "Question classification did not run after an earlier validation failure.",
            "decide_retrieval": "Retrieval routing did not run after an earlier workflow failure.",
            "retrieve_research_chunks": "Research retrieval did not run or did not complete successfully.",
            "assess_evidence": "Evidence assessment did not run or did not complete successfully.",
            "generate_answer": "Model generation did not run or did not complete successfully.",
            "validate_citations": "Citation validation did not run because no valid model output was available.",
        }
        for node, reason in skipped_reasons.items():
            if not any(item.node == node for item in trace):
                trace.append(ExecutionEvent(node=node, status="skipped", reason=reason))
        trace.append(ExecutionEvent(node="finish_error", status="completed", reason="Workflow terminated safely after validation or execution failure."))
        return {
            "trace": trace,
            "last_node": "finish_error",
            "limitation": state.error_message or "The workflow could not complete safely.",
        }

    def audited_node(node_name: str, handler):
        """Attach per-node latency and persist a sanitized node/retrieval audit record."""
        def invoke(raw_state: WorkflowState | dict[str, Any]) -> dict[str, Any]:
            state = _state(raw_state)
            started = perf_counter()
            try:
                patch = dict(handler(raw_state))
                latency_ms = round((perf_counter() - started) * 1000, 2)
                trace = list(patch.get("trace", state.trace))
                node_event = trace[-1] if trace else None
                if node_event and node_event.node == ("retrieve_research_chunks" if node_name == "skip_retrieval" else node_name):
                    node_event = node_event.model_copy(update={
                        "details": {**node_event.details, "latency_ms": latency_ms}
                    })
                    trace[-1] = node_event
                    patch["trace"] = trace
                status_value = node_event.status if node_event else "completed"
                reason = node_event.reason if node_event else "Graph node completed."
                error_code = (node_event.details or {}).get("error_code") if node_event else None
                common = {
                    "node": node_name,
                    "status": status_value,
                    "latency_ms": latency_ms,
                    "reason": reason,
                    "error_code": error_code,
                }
                _record_workflow_audit(db, state, "workflow_node", common)
                if node_name in ("retrieve_research_chunks", "skip_retrieval"):
                    settings_used = patch.get("retrieval_settings") or state.retrieval_settings or {}
                    chunks = patch.get("research_evidence") or state.research_evidence
                    _record_workflow_audit(
                        db,
                        state,
                        "retrieval_execution",
                        {
                            "status": "skipped" if node_name == "skip_retrieval" else status_value,
                            "model_name": settings_used.get("model_name"),
                            "model_version": settings_used.get("model_version"),
                            "embedding_dimension": settings_used.get("embedding_dimension"),
                            "top_k": state.top_k,
                            "topics": state.topics,
                            "selected_chunk_ids": [chunk.chunk_id for chunk in chunks],
                            "result_count": len(chunks),
                            "latency_ms": latency_ms,
                            "error_code": error_code,
                        },
                    )
                if node_name == "validate_citations" and node_event:
                    details = node_event.details or {}
                    _record_workflow_audit(
                        db,
                        state,
                        "citation_validation",
                        {
                            "status": "complete",
                            "accepted_count": details.get("accepted_count", 0),
                            "rejected_count": details.get("rejected_count", 0),
                            "conflict_count": len(patch.get("conflicting_evidence", state.conflicting_evidence)),
                        },
                    )
                return patch
            except Exception as exc:
                latency_ms = round((perf_counter() - started) * 1000, 2)
                _record_workflow_audit(
                    db,
                    state,
                    "workflow_node",
                    {
                        "node": node_name,
                        "status": "failed",
                        "latency_ms": latency_ms,
                        "reason": "Node raised an unhandled error.",
                        "error_code": type(exc).__name__,
                    },
                )
                raise
        return invoke

    builder = StateGraph(WorkflowState)
    builder.add_node("validate_question", audited_node("validate_question", validate_question_node))
    builder.add_node("classify_question", audited_node("classify_question", classify_question_node))
    builder.add_node("decide_retrieval", audited_node("decide_retrieval", decide_retrieval_node))
    builder.add_node("retrieve_research_chunks", audited_node("retrieve_research_chunks", retrieve_node))
    builder.add_node("skip_retrieval", audited_node("skip_retrieval", skip_retrieval_node))
    builder.add_node("assess_evidence", audited_node("assess_evidence", assess_evidence_node))
    builder.add_node("generate_answer", audited_node("generate_answer", generate_answer_node))
    builder.add_node("validate_citations", audited_node("validate_citations", validate_citations_node))
    builder.add_node("finish_unsupported", audited_node("finish_unsupported", finish_unsupported_node))
    builder.add_node("finish_error", audited_node("finish_error", finish_error_node))

    builder.add_edge(START, "validate_question")
    builder.add_conditional_edges(
        "validate_question",
        lambda state: "error" if state.workflow_status != WorkflowStatus.COMPLETE else "classify",
        {"error": "finish_error", "classify": "classify_question"},
    )
    builder.add_conditional_edges(
        "classify_question",
        lambda state: "unsupported" if state.question_type == WorkflowQuestionType.UNSUPPORTED_REQUEST else "supported",
        {"unsupported": "finish_unsupported", "supported": "decide_retrieval"},
    )
    builder.add_conditional_edges(
        "decide_retrieval",
        lambda state: "error" if state.workflow_status == WorkflowStatus.UNSUPPORTED else "retrieve" if state.retrieval_needed else "skip",
        {"error": "finish_unsupported", "retrieve": "retrieve_research_chunks", "skip": "skip_retrieval"},
    )
    builder.add_edge("retrieve_research_chunks", "assess_evidence")
    builder.add_edge("skip_retrieval", "assess_evidence")
    builder.add_edge("assess_evidence", "generate_answer")
    builder.add_conditional_edges(
        "generate_answer",
        lambda state: "error" if state.workflow_status != WorkflowStatus.COMPLETE else "validate",
        {"error": "finish_error", "validate": "validate_citations"},
    )
    builder.add_edge("validate_citations", END)
    builder.add_edge("finish_unsupported", END)
    builder.add_edge("finish_error", END)
    return builder.compile()


def _initial_state(request: WorkflowRequest, *, user_id: str | None = None) -> WorkflowState:
    return WorkflowState(
        query=request.query,
        request_id=uuid.uuid4().hex,
        user_id=user_id,
        session_id=request.session_id,
        correlation_id=request.correlation_id,
        patient_id=request.patient_id,
        mode=request.mode,
        top_k=request.top_k,
        topics=request.topics,
        expected_chunk_ids=request.expected_chunk_ids,
    )


def _response(state: WorkflowState) -> WorkflowResponse:
    return WorkflowResponse(
        request_id=state.request_id,
        session_id=state.session_id,
        correlation_id=state.correlation_id,
        status=state.workflow_status,
        query=state.query,
        mode=state.mode,
        patient_id=state.patient_id,
        question_type=state.question_type,
        source_mode=state.source_mode,
        retrieval_used=state.retrieval_needed and any(event.node == "retrieve_research_chunks" and event.status == "completed" for event in state.trace),
        retrieval_reason=state.retrieval_reason,
        evidence_coverage=state.evidence_coverage,
        evidence_assessment=state.evidence_assessment,
        research_evidence=state.research_evidence,
        general_knowledge_answer=state.general_knowledge_answer,
        patient_history_answer=state.patient_history_answer,
        research_answer=state.research_answer,
        claims=state.claims,
        citations=state.citations,
        unsupported_claims=state.unsupported_claims,
        conflicting_evidence=state.conflicting_evidence,
        limitation=state.limitation,
        error_message=state.error_message,
        urgent_escalation_message=state.urgent_escalation_message,
        trace=state.trace,
        retrieval_settings=state.retrieval_settings,
    )


def workflow_response_from_state(state: WorkflowState) -> WorkflowResponse:
    return _response(state)


def iter_workflow_states(
    db: Session,
    request: WorkflowRequest,
    *,
    provider: LLMProvider | None = None,
    user_id: str | None = None,
) -> Iterator[WorkflowState]:
    graph = _build_graph(db, provider)
    initial = _initial_state(request, user_id=user_id)
    started = perf_counter()
    _record_workflow_audit(
        db,
        initial,
        "question_submitted",
        {
            "question_length": len(request.query),
            "mode": request.mode.value,
            "top_k": request.top_k,
            "topics": request.topics,
            "patient_selected": bool(request.selected_patient_id or request.patient_id),
        },
    )
    final_state = None
    for value in graph.stream(initial.model_dump(), stream_mode="values", config={"recursion_limit": 16}):
        final_state = WorkflowState.model_validate(value)
        yield final_state
    if final_state:
        model = next((event.details.get("model") for event in final_state.trace if event.node == "generate_answer"), None)
        _record_workflow_audit(
            db,
            final_state,
            "workflow_completed",
            {
                "status": final_state.workflow_status.value,
                "latency_ms": round((perf_counter() - started) * 1000, 2),
                "retrieval_used": final_state.retrieval_needed,
                "model": model,
                "source_mode": final_state.source_mode.value,
            },
        )


def run_workflow(
    db: Session,
    request: WorkflowRequest,
    *,
    provider: LLMProvider | None = None,
    user_id: str | None = None,
) -> WorkflowResponse:
    graph = _build_graph(db, provider)
    initial = _initial_state(request, user_id=user_id)
    started = perf_counter()
    _record_workflow_audit(
        db,
        initial,
        "question_submitted",
        {
            "question_length": len(request.query),
            "mode": request.mode.value,
            "top_k": request.top_k,
            "topics": request.topics,
            "patient_selected": bool(request.selected_patient_id or request.patient_id),
        },
    )
    value = graph.invoke(initial.model_dump(), config={"recursion_limit": 16})
    final = WorkflowState.model_validate(value)
    if final.workflow_status == WorkflowStatus.COMPLETE and final.question_type is None:
        final.workflow_status = WorkflowStatus.ERROR
        final.error_message = "Graph completed without a question classification."
    model = next((event.details.get("model") for event in final.trace if event.node == "generate_answer"), None)
    _record_workflow_audit(
        db,
        final,
        "workflow_completed",
        {
            "status": final.workflow_status.value,
            "latency_ms": round((perf_counter() - started) * 1000, 2),
            "retrieval_used": final.retrieval_needed,
            "model": model,
            "source_mode": final.source_mode.value,
        },
    )
    return _response(final)


def workflow_progress_payload(state: WorkflowState) -> dict[str, Any]:
    """Compact event payload; it intentionally excludes prompts and private reasoning."""
    return {
        "type": "progress",
        "node": state.last_node,
        "session_id": state.session_id,
        "correlation_id": state.correlation_id,
        "source_mode": state.source_mode.value,
        "retrieval_needed": state.retrieval_needed,
        "retrieval_reason": state.retrieval_reason,
        "evidence_coverage": state.evidence_coverage.value,
        "research_evidence": [item.model_dump() for item in state.research_evidence],
        "retrieval_settings": state.retrieval_settings,
        "trace": [event.model_dump() for event in state.trace],
    }

