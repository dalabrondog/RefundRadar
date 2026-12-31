"""Fail on unreviewed findings, high severity, changed scope or expired reviews."""
import argparse
from datetime import date
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--folder", default=".tools/phase10")
args = parser.parse_args()
policy = json.loads(Path("security/reviewed-findings.json").read_text())
assert date.today() <= date.fromisoformat(policy["review_expires"]), "Security review expired; re-audit and review findings before updating policy."
folder = Path(args.folder)
def load(name):
    value = json.loads((folder / name).read_text(encoding="utf-8-sig"))
    assert "error" not in value, "Audit failed; do not treat missing results as clean."
    return value
root, frontend, python = load("npm-root-audit.json"), load("npm-frontend-audit.json"), load("python-audit.json")
assert frontend.get("metadata", {}).get("vulnerabilities", {}).get("total") == 0, "Frontend dependency findings require review."
package = json.loads(Path("package.json").read_text())
assert package["devDependencies"][policy["npm_root"]["direct_package"]] == policy["npm_root"]["version"], "CLI version changed; re-review the advisory scope."
npm_ids = set()
for finding in root["vulnerabilities"].values():
    assert finding["severity"] not in {"high", "critical"}, "High/critical development dependency finding."
    for item in finding["via"]:
        if isinstance(item, dict):
            npm_ids.add(item["url"].rstrip("/").rsplit("/", 1)[1])
assert npm_ids <= set(policy["npm_root"]["advisories"]), "Unreviewed npm advisory."
reviewed = {(item["package"], item["version"], item["id"]) for item in policy["python"]}
python_findings = []
for dependency in python["dependencies"]:
    assert not dependency.get("skip_reason"), "A Python dependency was not audited."
    for advisory in dependency.get("vulns", []):
        item = (dependency["name"], dependency["version"], advisory["id"])
        assert item in reviewed, "Unreviewed Python advisory."
        python_findings.append(item)
print(json.dumps({"policy_passed": True, "remaining_reviewed_npm_advisories": sorted(npm_ids), "remaining_reviewed_python_findings": python_findings, "review_expires": policy["review_expires"], "clean_dependency_claim": not npm_ids and not python_findings}))
