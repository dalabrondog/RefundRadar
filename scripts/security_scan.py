"""Local/source/history credential scan. Findings never include secret values."""
from pathlib import Path
import json
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = {"node_modules", ".venv", "audit-venv", ".rag", ".emulator-data", ".emulator-backups", ".git", "__pycache__"}
TEXT = {".py", ".ts", ".tsx", ".mjs", ".js", ".json", ".md", ".css", ".html", ".log", ".txt", ".yml", ".yaml", ".example"}
PATTERNS = {
    "google_api_key": re.compile(r"AIza[0-9A-Za-z_-]{35}"),
    "github_token": re.compile(r"(?:ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{40,})"),
    "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "literal_secret": re.compile(r'''(?im)(?:GEMINI_API_KEY|RAZORPAY_TEST_KEY_SECRET|RAZORPAY_WEBHOOK_SECRET|gemini_api_key|razorpay_test_key_secret)[ \t]*[=:][ \t]*["']?([A-Za-z0-9_-]{20,})'''),
}
def placeholder(value):
    return value.lower().startswith(("synthetic", "your_", "test-", "test_", "replace_", "dummy", "example"))
def inspect(text, known=()):
    found = set()
    if any(value and value in text for value in known):
        found.add("configured_private_secret")
    for name, regex in PATTERNS.items():
        for match in regex.finditer(text):
            if name != "literal_secret" or not placeholder(match.group(1)):
                found.add(name)
    return sorted(found)

def main():
    from dotenv import dotenv_values
    private_env = ROOT / "backend/.env"
    values = dotenv_values(private_env) if private_env.is_file() else {}
    known = [v for k, v in values.items() if v and any(s in k for s in ("GEMINI_API_KEY", "KEY_SECRET", "WEBHOOK_SECRET"))]
    findings, scanned = [], 0
    for path in ROOT.rglob("*"):
        relative = path.relative_to(ROOT)
        if not path.is_file() or any(part in EXCLUDED for part in relative.parts) or path == private_env or not path.resolve().is_relative_to(ROOT):
            continue
        if path.suffix not in TEXT and not path.name.startswith(".env"):
            continue
        # Public processed JSON is included; binary tools, models and caches are not.
        if path.stat().st_size > 20_000_000:
            continue
        problems = inspect(path.read_text(encoding="utf-8", errors="ignore"), known)
        scanned += 1
        if problems:
            findings.append({"path": relative.as_posix(), "kinds": problems})
    history = "not_a_git_repository"
    result = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if result.returncode == 0 and Path(result.stdout.strip()).resolve() == ROOT:
        history = "scanned_all_available_git_objects"
        objects = subprocess.check_output(["git", "-C", str(ROOT), "rev-list", "--objects", "--all"], text=True)
        for line in objects.splitlines():
            oid, _, name = line.partition(" ")
            if not name or (Path(name).suffix not in TEXT and ".env" not in Path(name).name):
                continue
            if subprocess.check_output(["git", "-C", str(ROOT), "cat-file", "-t", oid], text=True).strip() != "blob":
                continue
            text = subprocess.check_output(["git", "-C", str(ROOT), "cat-file", "blob", oid]).decode("utf-8", errors="ignore")
            problems = inspect(text, known)
            if problems:
                findings.append({"path": name, "git_object": oid, "kinds": problems})
    ignores = (ROOT / ".gitignore").read_text()
    assert all(rule in ignores.splitlines() for rule in (".env", ".env.*", ".tools/", ".emulator-data/", ".emulator-backups/"))
    report = {"files_scanned": scanned, "history": history, "findings": findings, "secrets_printed": False}
    output = ROOT / ".tools/phase10"
    output.mkdir(parents=True, exist_ok=True)
    (output / "secret-scan.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report))
    return 1 if findings else 0

if __name__ == "__main__":
    sys.exit(main())
