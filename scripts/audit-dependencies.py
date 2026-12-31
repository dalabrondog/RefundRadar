"""Capture real audit JSON, then apply the explicit expiring review policy."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
parser = argparse.ArgumentParser()
parser.add_argument("--pip-audit", required=True, help="Path to the isolated pip-audit executable")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
out = root / ".tools/phase10"
out.mkdir(parents=True, exist_ok=True)
for name, cwd in (("root", root), ("frontend", root / "frontend")):
    command = ["npm.cmd" if os.name == "nt" else "npm", "audit", "--json"]
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
    if result.returncode not in (0, 1): raise SystemExit("npm audit could not complete")
    value = json.loads(result.stdout)
    (out / f"npm-{name}-audit.json").write_text(json.dumps(value), encoding="utf-8")
result = subprocess.run([args.pip_audit, "--disable-pip", "--no-deps", "-r", str(root / "backend/requirements.txt"), "--format", "json", "--output", str(out / "python-audit.json")])
if result.returncode not in (0, 1): raise SystemExit("Python audit could not complete")
subprocess.run([sys.executable, "scripts/check-dependency-audits.py"], cwd=root, check=True)
