"""Pinned sparse fetch + offline normalization. No runtime network dependency."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.analytics_ingestion import normalize

ROOT = Path(__file__).resolve().parents[2]
REVISION = "1239e9fa2c930c9a985c8bc9ab7d68da23e0b71c"
parser = argparse.ArgumentParser()
parser.add_argument("--fetch", action="store_true", help="Fetch only official transaction subtrees at the pinned revision")
args = parser.parse_args()
source = ROOT / ".tools/phonepe-source"
retrieval_file = ROOT / ".tools/phonepe-retrieval.json"
def git(*args):
    return subprocess.check_output(["git", "-C", str(source), *args], text=True).strip()
if args.fetch:
    if not source.exists():
        subprocess.run(["git", "clone", "--filter=blob:none", "--no-checkout", "--depth", "1", "https://github.com/PhonePe/pulse.git", str(source)], check=True)
    if git("remote", "get-url", "origin") != "https://github.com/PhonePe/pulse.git":
        raise SystemExit("Refusing a source checkout with an unexpected remote")
    if git("status", "--porcelain"):
        raise SystemExit("Source checkout has local changes; refusing to overwrite")
    subprocess.run(["git", "-C", str(source), "fetch", "--depth", "1", "origin", REVISION], check=True)
    git("sparse-checkout", "set", "data/aggregated/transaction", "data/map/transaction")
    git("checkout", "--detach", REVISION)
    retrieval_file.write_text(json.dumps({"revision": REVISION, "retrieved_at": datetime.now(timezone.utc).isoformat()}, indent=2), encoding="utf-8")
if not source.exists() or git("rev-parse", "HEAD") != REVISION:
    raise SystemExit("Pinned official source missing; rerun with --fetch")
paths = [p for p in git("ls-tree", "-r", "--name-only", REVISION, "--", "data/aggregated/transaction", "data/map/transaction").splitlines() if p.endswith(".json")]
if not retrieval_file.is_file():
    raise SystemExit("Source retrieval receipt missing; rerun with --fetch")
retrieval = json.loads(retrieval_file.read_text(encoding="utf-8"))
if retrieval["revision"] != REVISION:
    raise SystemExit("Source retrieval receipt refers to another revision")
result = normalize(source, REVISION, retrieval["retrieved_at"], expected_paths=paths)
target = ROOT / "data/phonepe"
target.mkdir(parents=True, exist_ok=True)
encoded = result.model_dump_json().encode()
# Atomic file replacement: failed validation never replaces the last good data.
temporary = target / "pulse.json.tmp"
temporary.write_bytes(encoded)
temporary.replace(target / "pulse.json")
shutil.copyfile(source / "LICENSE", target / "LICENSE")
(target / "manifest.json").write_text(json.dumps({"revision": REVISION, "processed_sha256": hashlib.sha256(encoded).hexdigest(), "schema_version": 1}, indent=2), encoding="utf-8")
print(json.dumps({"revision": REVISION, "periods": len(result.metadata.periods), "first": result.metadata.periods[0].id, "last": result.metadata.periods[-1].id, "states": len(result.metadata.states), "files": result.metadata.source_files, "aggregate_rows": len(result.aggregates), "category_rows": len(result.categories), "processed_bytes": len(encoded), "district_count_differences": result.metadata.district_reconciliation_differences}))
