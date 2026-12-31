"""Regenerate public inventories from source/locks/OpenAPI; never read secrets."""
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
os.environ.update(REFUNDRADAR_STORAGE_MODE="memory", REFUNDRADAR_ENVIRONMENT="test",
                  REFUNDRADAR_GEMINI_ENABLED="false", REFUNDRADAR_RAZORPAY_ENABLED="false")
sys.path.insert(0, str(ROOT / "backend"))
from app.core.config import Settings
from app.main import create_app

def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))

python = dict(re.findall(r"^([a-zA-Z0-9_.-]+)==([^\s;]+)", (ROOT / "backend/requirements.txt").read_text(encoding="utf-8"), re.M))
inventory = {"meaning": "Locked dependency versions including transitive and optional platform packages, not a claim that every optional package is installed.", "python": python}
direct_tables = []
for scope, folder in (("root", ""), ("frontend", "frontend/")):
    package, lock = load(folder + "package.json"), load(folder + "package-lock.json")
    inventory[scope] = {path: {"version": value["version"], "dev": value.get("dev", False), "optional": value.get("optional", False)}
                        for path, value in lock["packages"].items() if path and "version" in value}
    for category in ("dependencies", "devDependencies"):
        for name in package.get(category, {}):
            version = lock["packages"]["node_modules/" + name]["version"]
            direct_tables.append(f"| {scope} | `{name}` | {version} | {category} |")
(ROOT / "docs/DEPENDENCY-INVENTORY.json").write_text(json.dumps(inventory, indent=2) + "\n", encoding="utf-8")

app = create_app(Settings(_env_file=None, storage_mode="memory", environment="test"))
schema = app.openapi()
def model(value):
    if "$ref" in value: return value["$ref"].rsplit("/", 1)[1]
    if value.get("type") == "array": return "list[" + model(value["items"]) + "]"
    return value.get("type", "JSON")
api_rows, count = [], 0
for path, operations in schema["paths"].items():
    for method, operation in operations.items():
        if method not in ("get", "post", "put", "delete", "patch"): continue
        count += 1
        body = operation.get("requestBody", {}).get("content", {})
        request = ", ".join(model(x.get("schema", {})) for x in body.values()) or "query/path or none"
        response = next((v for k, v in operation["responses"].items() if k.startswith("2")), {})
        result = ", ".join(model(x.get("schema", {})) for x in response.get("content", {}).values()) or "text/empty"
        api_rows.append(f"| {method.upper()} | `{path}` | {request} | {result} | {operation.get('summary', '')} |")

excluded = {"node_modules", ".venv", "venv", ".tools", ".rag", ".emulator-data", ".emulator-backups", ".firebase", ".git", "__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache", "htmlcov", "dist", "build", "coverage", "playwright-report", "test-results", ".container-data", ".audit-reports"}
files = []
for path in ROOT.rglob("*"):
    rel = path.relative_to(ROOT)
    if not path.is_file() or any(part in excluded or part.startswith("firebase-export-") for part in rel.parts): continue
    if path.name.startswith(".env") and path.name != ".env.example": continue
    if path.suffix in {".log", ".pyc", ".tsbuildinfo", ".pem", ".key"}: continue
    if any(word in path.name.lower() for word in ("credentials", "service-account")): continue
    files.append(rel.as_posix())
files.sort()
tree = {}
for name in files:
    node = tree
    for part in name.split("/"): node = node.setdefault(part, {})
def render(node, prefix=""):
    lines = []
    for i, (name, child) in enumerate(sorted(node.items())):
        last = i == len(node) - 1
        lines.append(prefix + ("`-- " if last else "|-- ") + name + ("/" if child else ""))
        if child: lines.extend(render(child, prefix + ("    " if last else "|   ")))
    return lines
appendix = f"""
## Generated API inventory

Generated from FastAPI OpenAPI: **{count} application operations**, all prefixed `/api/v1`. Query/path constraints and full Pydantic schemas are available in `/docs` and `/openapi.json`. Standard documentation routes also expose GET `/docs`, `/redoc`, `/openapi.json` and `/docs/oauth2-redirect`. Test-only `_test` fixture controls are absent from the production schema.

| Method | Endpoint | Request body | Successful response | Purpose |
| --- | --- | --- | --- | --- |
""" + "\n".join(api_rows) + """

## Generated technology/dependency inventory

Runtime foundations: Python 3.14.3, Node 24.14.1, npm 11.11.0, Java 25.0.1, Git 2.52.0.windows.1, Tesseract 5.5.6.20261219 with English traineddata, Firestore Emulator 1.23.0 and Emulator UI 1.15.1. The Linux image and CI targets use CPU Torch explicitly; containers are not locally executed.

All direct JavaScript dependencies are listed below. [DEPENDENCY-INVENTORY.json](DEPENDENCY-INVENTORY.json) contains every locked transitive/optional JavaScript package path/version as well as Python pins. Lockfiles remain authoritative; optional packages for other operating systems need not be installed locally. No production dependency was added during Phase 10. The isolated audit tool is pip-audit 2.10.1.

| Scope | Package | Locked version | Category |
| --- | --- | --- | --- |
""" + "\n".join(direct_tables) + f"\n\nAll **{len(python)}** locked Python packages:\n\n| Package | Version |\n| --- | --- |\n" + "\n".join(f"| `{name}` | {version} |" for name, version in sorted(python.items())) + f"""

## Complete filtered project file tree

**{len(files)} files** below. The tree includes source, lockfiles, public samples, documentation and configuration. Deliberately excluded: private `.env`/keys, installed dependencies, virtual environments, model caches, generated build/cache files, logs, temporary exports, emulator backups and `.tools` verification artifacts. Those local/generated directories are described above and are not distributable source. Rebuild this inventory with `backend/.venv/Scripts/python.exe scripts/generate-audit-inventory.py` after changing project files.

```text
refund radar/
""" + "\n".join(render(tree)) + "\n```\n"
path = ROOT / "docs/FINAL-TECHNICAL-AUDIT.md"
marker = "<!-- GENERATED INVENTORY: the script preserves the narrative above. -->"
text = path.read_text(encoding="utf-8")
assert marker in text
path.write_text(text.split(marker)[0] + marker + "\n" + appendix, encoding="utf-8")
print(json.dumps({"public_source_files": len(files), "api_operations": count, "python_pins": len(python), "javascript_locked_package_paths": {scope: len(inventory[scope]) for scope in ("root", "frontend")}}))
