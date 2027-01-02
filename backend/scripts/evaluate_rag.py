"""Real local embedding/retrieval metrics; no Gemini call and no mocked vectors."""
from datetime import date
import json
import argparse
from pathlib import Path
import sys
from time import perf_counter
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.rag.index import LocalIndex
from app.services.rag.knowledge import MODEL, REVISION, applicable
from app.services.rag.assistant import canonical_topic
from app.services.regulatory import load_catalog

root = Path(__file__).resolve().parents[2] / "data/samples/rag"
parser = argparse.ArgumentParser()
parser.add_argument("--output", type=Path, default=root / "evaluation.json")
args = parser.parse_args()
cases = json.loads((root / "evaluation-cases.json").read_text())
index = LocalIndex()
sources = {s.id: s for s in load_catalog().sources}
rows = []
for case in cases:
    begin = perf_counter()
    day = date.fromisoformat(case["date"])
    found = index.search(case["question"], day, top_k=4) if canonical_topic(case["question"]) else []
    ids = [p.id for p in found]
    relevant = set(case["relevant"])
    rank = next((i + 1 for i, p in enumerate(found) if p.id in relevant), None)
    valid = all(p.source_id in sources and sources[p.source_id].url == p.url and applicable(p, day) for p in found)
    rows.append({**case, "retrieved": [{"id": p.id, "score": p.score} for p in found], "hit_at_1": bool(rank == 1), "hit_at_4": bool(rank), "recall_at_4": len(set(ids) & relevant) / len(relevant) if relevant else None, "reciprocal_rank": 1 / rank if rank else 0, "citation_provenance_valid": valid, "correct_abstention": not found if not relevant else None, "duration_ms": round((perf_counter()-begin)*1000)})
positive = [r for r in rows if r["relevant"]]
negative = [r for r in rows if not r["relevant"]]
summary = {"answerable_cases": len(positive), "unanswerable_cases": len(negative), "hit_at_1": sum(r["hit_at_1"] for r in positive) / len(positive), "hit_at_4": sum(r["hit_at_4"] for r in positive) / len(positive), "recall_at_4": sum(r["recall_at_4"] for r in positive) / len(positive), "mrr_at_4": sum(r["reciprocal_rank"] for r in positive) / len(positive), "abstention_accuracy": sum(r["correct_abstention"] for r in negative) / len(negative), "retrieved_citation_provenance_valid": all(r["citation_provenance_valid"] for r in rows)}
report = {"model": MODEL, "revision": REVISION, "index_version": index.version, "dimensions": 384, "metric": "normalized inner product/cosine", "summary": summary, "cases": rows, "limitations": "Small hand-labelled scoped dataset; not a general benchmark. Citation metric checks source/interval provenance, not semantic entailment. No Gemini generation was used in this evaluation."}
args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(summary, indent=2))
