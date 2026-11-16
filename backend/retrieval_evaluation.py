"""Measure document-level Recall@k for the small, labeled retrieval query set."""

import argparse
import json
from pathlib import Path
from statistics import mean

from backend.app.config import settings
from backend.app.database import SessionLocal
from backend.app.services.retrieval_service import search_research_chunks


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CASES = PROJECT_ROOT / "backend" / "evaluation" / "retrieval_queries.json"


def evaluate(top_k: int, cases_path: Path = DEFAULT_CASES) -> dict:
    cases = json.loads(cases_path.read_text(encoding="utf-8"))
    per_query = []
    with SessionLocal() as db:
        for case in cases:
            response = search_research_chunks(
                db,
                query=case["query"],
                top_k=top_k,
                topics=[],
            )
            expected = set(case["relevant_source_keys"])
            retrieved = [result.source_key for result in response.results]
            retrieved_expected = expected.intersection(retrieved)
            recall = len(retrieved_expected) / len(expected) if expected else 1.0
            per_query.append(
                {
                    "id": case["id"],
                    "query": case["query"],
                    "expected_source_keys": sorted(expected),
                    "retrieved_source_keys": retrieved,
                    "recall_at_k": recall,
                    "hit": bool(retrieved_expected),
                }
            )

    return {
        "metric": f"document_recall_at_{top_k}",
        "macro_recall_at_k": mean(row["recall_at_k"] for row in per_query) if per_query else 0.0,
        "query_hit_rate_at_k": mean(float(row["hit"]) for row in per_query) if per_query else 0.0,
        "query_count": len(per_query),
        "model_settings": {
            "provider": settings.EMBEDDING_PROVIDER,
            "model_name": settings.EMBEDDING_MODEL_NAME,
            "configured_revision": settings.EMBEDDING_MODEL_REVISION,
            "top_k": top_k,
        },
        "score_note": "Cosine similarity ranks semantic closeness; it is not a probability of correctness.",
        "queries": per_query,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--top-k", type=int, default=settings.RETRIEVAL_DEFAULT_TOP_K)
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args(argv)
    if not 1 <= args.top_k <= settings.RETRIEVAL_MAX_TOP_K:
        parser.error(f"--top-k must be between 1 and {settings.RETRIEVAL_MAX_TOP_K}")

    report = evaluate(args.top_k, args.cases)
    rendered = json.dumps(report, indent=2, ensure_ascii=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
