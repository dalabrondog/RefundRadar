"""Independent raw-record checks against the running public analytics API."""
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / ".tools/phonepe-source"
BASE = "http://localhost:8000/api/v1"
def get(path):
    response = requests.get(BASE + path, timeout=15)
    assert response.ok, f"Source comparison failed: HTTP {response.status_code}"
    return response.json()
def raw(path):
    return json.loads((SOURCE / path).read_text(encoding="utf-8"), parse_float=Decimal)["data"]
def national(year, quarter):
    rows = raw(f"data/map/transaction/hover/country/india/{year}/{quarter}.json")["hoverDataList"]
    return sum(r["metric"][0]["count"] for r in rows), sum((r["metric"][0]["amount"] for r in rows), Decimal(0))
def change(current, prior):
    return ((current - prior) / prior * 100).quantize(Decimal(".01"), rounding=ROUND_HALF_UP)

before = get("/workspace")
sandbox = get("/sandbox/orders")
meta = get("/analytics/metadata")
summary = get("/analytics/summary?year=2026&quarter=3")
count, value = national(2026, 3)
assert count == summary["metrics"]["count"]
assert value == Decimal(summary["metrics"]["value_inr"])
assert (value / count).quantize(Decimal(".01"), rounding=ROUND_HALF_UP) == Decimal(summary["metrics"]["average_inr"])
for comparison, year, quarter in [("qoq", 2026, 2), ("yoy", 2025, 3)]:
    previous_count, previous_value = national(year, quarter)
    assert change(Decimal(count), Decimal(previous_count)) == Decimal(summary[comparison]["count_percent"])
    assert change(value, previous_value) == Decimal(summary[comparison]["value_percent"])
state_source = next(r["metric"][0] for r in raw("data/map/transaction/hover/country/india/2026/3.json")["hoverDataList"] if r["name"] == "karnataka")
state = get("/analytics/summary?year=2026&quarter=3&state=karnataka")
assert state["metrics"]["count"] == state_source["count"]
assert Decimal(state["metrics"]["value_inr"]) == state_source["amount"]
category_source = {r["name"]: r["paymentInstruments"][0]["count"] for r in raw("data/aggregated/transaction/country/india/state/karnataka/2026/3.json")["transactionData"]}
categories = get("/analytics/categories?year=2026&quarter=3&state=karnataka")
assert {r["name"]: r["count"] for r in categories} == category_source
assert all(r["value_inr"] is None for r in categories)
districts = get("/analytics/districts?year=2026&quarter=3&state=karnataka")
source_districts = raw("data/map/transaction/hover/country/india/state/karnataka/2026/3.json")["hoverDataList"]
assert sum(r["count"] for r in districts) == sum(r["metric"][0]["count"] for r in source_districts) == state_source["count"]
top = max(source_districts, key=lambda r: r["metric"][0]["count"])
assert top["metric"][0]["count"] == districts[0]["count"]
assert top["metric"][0]["amount"] == Decimal(districts[0]["value_inr"])
processed = json.loads((ROOT / "data/phonepe/pulse.json").read_text())
assert all(hashlib.sha256((SOURCE / path).read_bytes()).hexdigest() == digest for path, digest in processed["metadata"]["source_hashes"].items())
assert get("/workspace") == before and get("/sandbox/orders") == sandbox
proof = {"revision": meta["revision"], "source_file_hashes_verified": len(processed["metadata"]["source_hashes"]), "national_count": count, "national_value_inr": str(value), "national_average_inr": summary["metrics"]["average_inr"], "karnataka_count": state_source["count"], "karnataka_value_inr": str(state_source["amount"]), "leading_karnataka_district_count": districts[0]["count"], "karnataka_districts": len(districts), "qoq_yoy_against_raw_sources": True, "categories_against_raw_sources": True, "internal_and_sandbox_snapshots_unchanged": True}
folder = ROOT / ".tools/phase9"
folder.mkdir(parents=True, exist_ok=True)
(folder / "source-audit.json").write_text(json.dumps(proof, indent=2), encoding="utf-8")
print(json.dumps(proof))
