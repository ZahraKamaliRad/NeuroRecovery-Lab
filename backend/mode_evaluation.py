"""Run a reproducible mode-behavior comparison against the configured corpus and model.

This calls the configured model for each query/mode pair. It reports observable workflow
behavior (retrieval, passages, citation validity, and completion), not answer correctness.
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from backend.app.database import SessionLocal
from backend.app.schemas.workflow import WorkflowRequest
from backend.app.services.workflow_service import run_workflow

QUESTIONS = [
    {"id": "paper-specific", "query": "For synthetic patient P-001, what does the Cochrane review report about psychosocial interventions for alcohol use disorder?"},
    {"id": "evidence-summary", "query": "For synthetic patient P-001, how does research about treatment retention and ongoing care relate to the case?"},
    {"id": "unsupported-corpus", "query": "For synthetic patient P-001, what does the corpus say about the 2026 neurofeedback trial for gaming disorder?"},
]
MODES = ("general_knowledge", "rag", "both")


def evaluate() -> dict:
    rows = []
    with SessionLocal() as db:
        for question in QUESTIONS:
            for mode in MODES:
                result = run_workflow(db, WorkflowRequest(query=question["query"], patient_id="P-001", mode=mode))
                valid_ids = {item.citation_id for item in result.research_evidence}
                cited_ids = {citation_id for claim in result.claims for citation_id in claim.citation_ids}
                rows.append({
                    "question_id": question["id"], "query": question["query"], "mode": mode,
                    "status": result.status.value, "retrieval_used": result.retrieval_used,
                    "retrieved_chunk_count": len(result.research_evidence),
                    "citation_count": sum(len(claim.citation_ids) for claim in result.claims),
                    "all_research_citations_valid": cited_ids.issubset(valid_ids),
                    "evidence_coverage": result.evidence_coverage.value,
                    "answer_available": bool(result.research_answer or result.general_knowledge_answer),
                    "error": result.error_message,
                })
    summary = {}
    for mode in MODES:
        selected = [row for row in rows if row["mode"] == mode]
        summary[mode] = {
            "queries": len(selected),
            "retrieval_runs": sum(row["retrieval_used"] for row in selected),
            "passages_returned": sum(row["retrieved_chunk_count"] for row in selected),
            "valid_citation_runs": sum(row["all_research_citations_valid"] for row in selected),
            "completed_runs": sum(row["status"] == "complete" for row in selected),
        }
    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "evaluation_kind": "live_workflow_behavior; not a clinical or factual quality evaluation",
        "provider_and_embedding_configuration": "Recorded in each workflow's trace/retrieval_settings; secrets excluded",
        "questions": QUESTIONS, "mode_summary": summary, "runs": rows,
        "limitations": [
            "Answer truth and clinical usefulness were not independently graded.",
            "A retrieval count is not evidence of relevance; inspect returned passages and source PDFs.",
            "The configured DeepSeek provider is called for supported questions and may incur provider cost.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("reports/mode-evaluation-latest.json"))
    args = parser.parse_args()
    report = evaluate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(report['runs'])} mode/query runs to {args.output}")
    for mode, metrics in report["mode_summary"].items():
        print(f"{mode}: retrieval={metrics['retrieval_runs']}/{metrics['queries']}, chunks={metrics['passages_returned']}, complete={metrics['completed_runs']}/{metrics['queries']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
