"""Measured local OCR evaluation; never supplies fabricated or fallback recognition."""
import json
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.config import Settings
from app.services.ocr import OCRService
from app.services.errors import DomainError

root = Path(__file__).resolve().parents[2] / "data/samples/ocr"
parser = argparse.ArgumentParser()
parser.add_argument("--output", type=Path, default=root / "evaluation.json")
args = parser.parse_args()
service = OCRService(Settings())
status = service.status()
if not status["available"]:
    print(json.dumps({"blocked": True, "reason": status["message"]}))
    raise SystemExit(2)
results = []
for case in json.loads((root / "labels.json").read_text()):
    for strategy in ("original", "contrast", "threshold", "auto"):
        row = {"file": case["file"], "strategy": strategy}
        try:
            result = service.extract((root / case["file"]).read_bytes(), strategy)
            fields = {}
            for key, expected in case["expected"].items():
                actual = getattr(result.fields, key)
                fields[key] = {"expected": expected, "actual": actual.value, "state": actual.state, "outcome": "correct" if actual.value == expected else "missing" if actual.value is None else "incorrect"}
            # Also measure false positives on deliberately absent fields.
            row.update(fields=fields, unexpected=[key for key in type(result.fields).model_fields if key not in case["expected"] and getattr(result.fields, key).value is not None], duration_ms=result.duration_ms, selected=result.selected_strategy)
        except DomainError as error:
            row.update(error=error.code, message=error.message, fields={key: {"expected": expected, "actual": None, "outcome": "missing"} for key, expected in case["expected"].items()})
        results.append(row)
summary = {}
for strategy in ("original", "contrast", "threshold", "auto"):
    rows = [row for row in results if row["strategy"] == strategy]
    outcomes = [field["outcome"] for row in rows for field in row["fields"].values()]
    counts = {outcome: outcomes.count(outcome) for outcome in ("correct", "incorrect", "missing")}
    summary[strategy] = {**counts, "labelled_fields": len(outcomes), "accuracy_percent": round(100 * counts["correct"] / len(outcomes), 2), "false_positives": sum(len(row.get("unexpected", [])) for row in rows), "mean_duration_ms": round(sum(row.get("duration_ms", 0) for row in rows if "duration_ms" in row) / max(1, sum("duration_ms" in row for row in rows))), "failed_images": sum("error" in row for row in rows)}
report = {"engine": status, "summary": summary, "cases": results, "note": "Six original synthetic layouts; not a representative real-world accuracy estimate. Missing and ambiguous readings count as missing; false positives reported separately. Failed-image durations are excluded from timing averages."}
args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
