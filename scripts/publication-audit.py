"""Measure an initial publication candidate without a commit, remote or root .git.

Git metadata/index/pack stay inside ignored .tools/phase13. No private file is
staged in the real workspace. --copy-to creates a clean source-only test copy.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from dotenv import dotenv_values
from security_scan import inspect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / ".tools/phase13"
META = OUT / "publication-preview.git"


def command(*args, data=None):
    return subprocess.run(["git", "--git-dir=" + str(META), "--work-tree=" + str(ROOT),
        "-c", "core.autocrlf=false", "-c", "core.excludesFile=" + str(OUT / "empty-excludes"), *args],
        input=data, capture_output=True, check=True).stdout


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--copy-to", type=Path)
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "empty-excludes").write_text("")
    if not META.exists():
        subprocess.run(["git", "init", "--bare", str(META)], capture_output=True, check=True)
    # Discard only this audit's index. --empty never touches working-tree files.
    command("read-tree", "--empty")
    names = command("ls-files", "--others", "--exclude-standard", "-z").decode("utf-8").split("\0")
    names = [name for name in names if name]
    probes = ["backend/.env", "frontend/.env.production", "backend/private.env", "backend/secrets.json",
        "backend/.venv/Scripts/python.exe", "frontend/node_modules/firebase/package.json",
        "backend/.rag/model/model.safetensors", "data/model.onnx", ".tools/phase13/result.json",
        ".emulator-data/firebase-export-metadata.json", ".auth-emulator-data/accounts.json",
        "frontend/dist/index.html", ".vercel/project.json", "notes.tmp", "private-key.pem"]
    exclusions = {}
    for name in probes:
        result = subprocess.run(["git", "--git-dir=" + str(META), "--work-tree=" + str(ROOT),
            "check-ignore", "--no-index", "-q", "--", name], capture_output=True)
        exclusions[name] = result.returncode == 0
    assert all(exclusions.values()), "Publication exclusion probe failed."
    assert "backend/.env.example" in names and "frontend/.env.example" in names
    assert not any(part in {"node_modules", ".venv", ".rag", ".tools", ".emulator-data"} for name in names for part in Path(name).parts)
    # This is an isolated preview index, never the application's Git index.
    command("add", "--all", "--", ".")
    tree = command("write-tree").decode().strip()
    entries = command("ls-files", "--stage", "-z").decode("utf-8").split("\0")
    rows = []
    for entry in entries:
        if not entry:
            continue
        metadata, name = entry.split("\t", 1)
        oid = metadata.split()[1]
        size = int(command("cat-file", "-s", oid))
        rows.append({"path": name, "git_blob_bytes": size, "working_file_bytes": (ROOT / name).stat().st_size, "oid": oid})
    private = dotenv_values(ROOT / "backend/.env") if (ROOT / "backend/.env").exists() else {}
    known = [value for key, value in private.items() if value and any(part in key for part in ("GEMINI_API_KEY", "KEY_SECRET", "WEBHOOK_SECRET"))]
    findings, scanned = [], 0
    for row in rows:
        content = command("cat-file", "blob", row["oid"])
        if b"\0" in content or len(content) > 20_000_000:
            continue
        problems = inspect(content.decode("utf-8", errors="ignore"), known)
        scanned += 1
        if problems:
            findings.append({"path": row["path"], "kinds": problems})
    assert not findings, "Candidate secret scan failed; inspect paths locally before publication."
    objects = command("ls-tree", "-r", "-t", tree).decode().splitlines()
    ids = sorted({tree, *(row.split()[2] for row in objects)})
    pack = command("pack-objects", "--stdout", data=("\n".join(ids) + "\n").encode())
    (OUT / "publication-preview.pack").write_bytes(pack)
    report = {"root_git_repository_exists": (ROOT / ".git").exists(), "commits_created": 0,
        "files": rows, "candidate_file_count": len(rows),
        "working_file_bytes": sum(row["working_file_bytes"] for row in rows),
        "git_blob_bytes": sum(row["git_blob_bytes"] for row in rows),
        "local_git_pack_bytes": len(pack), "tree": tree,
        "files_above_50_MiB": [row["path"] for row in rows if row["git_blob_bytes"] > 50 * 1024**2],
        "files_above_100_MiB": [row["path"] for row in rows if row["git_blob_bytes"] > 100 * 1024**2],
        "exclusions": exclusions, "public_env_examples_included": True,
        "candidate_text_files_scanned": scanned, "secret_findings": findings,
        "largest": sorted(rows, key=lambda row: row["git_blob_bytes"], reverse=True)[:10]}
    if args.copy_to:
        destination = args.copy_to.resolve()
        if destination.exists():
            raise SystemExit("Choose a new empty clean-copy directory; existing files are never overwritten.")
        destination.mkdir(parents=True)
        command("checkout-index", "--all", "--prefix=" + destination.as_posix() + "/")
        for name in ["pulse.json", "LICENSE", "manifest.json"]:
            original = ROOT / "data/phonepe" / name
            copied = destination / "data/phonepe" / name
            assert hashlib.sha256(original.read_bytes()).digest() == hashlib.sha256(copied.read_bytes()).digest()
        assert not (destination / "backend/.env").exists()
        assert not (destination / "backend/.rag").exists()
        report["clean_copy"] = str(destination)
        report["dataset_bytes_survive_git_checkout"] = True
    (OUT / "publication-size.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key not in {"files", "largest"}}))


if __name__ == "__main__":
    main()
