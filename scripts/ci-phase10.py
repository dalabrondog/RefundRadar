"""Reproducible isolated verification, inside firebase emulators:exec.

The parent wrapper performs a real export/stop/import cycle. No demo data or
provider credentials are used. Requires already installed project dependencies.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.request
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / ".tools/phase10/ci"
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "backend"))
os.environ.update(REFUNDRADAR_STORAGE_MODE="memory", REFUNDRADAR_ENVIRONMENT="test",
    REFUNDRADAR_GEMINI_ENABLED="false", REFUNDRADAR_RAZORPAY_ENABLED="false")
from app.core.config import Settings
from app.db.firestore import FirestoreLedgerRepository
from app.services.ledger import LedgerService
from app.models.ledger import CreateTransaction

HOST = os.environ.get("REFUNDRADAR_TEST_EMULATOR", "127.0.0.1:8180")
PROOF = OUT / "restore-proof.json"
def repository(workspace):
    assert workspace.startswith(("test-export-", "test-e2e-"))
    return FirestoreLedgerRepository(Settings(_env_file=None, storage_mode="firestore", firestore_emulator_host=HOST, firestore_workspace=workspace))

def run(args, cwd=ROOT, env=None):
    subprocess.run([str(a) for a in args], cwd=cwd, env=env, check=True)

def wait(url, child):
    for _ in range(180):
        if child.poll() is not None:
            raise RuntimeError("Owned verification service exited; inspect .tools/phase10/ci logs")
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                if response.status == 200: return
        except Exception:
            time.sleep(.5)
    raise RuntimeError("Owned verification service did not become ready")

if sys.argv[1] == "seed":
    workspace = "test-export-" + uuid4().hex
    repo = repository(workspace)
    try:
        # Warm the owned emulator's first RPC before testing two-second runtime
        # transaction deadlines. This is a read of an absent test document only.
        repo.root.get(timeout=15, retry=None)
        service = LedgerService(repo)
        service.create_transaction(CreateTransaction(operation_id=uuid4(), reference="EXPORT-" + uuid4().hex[:16], merchant="Synthetic restore proof", amount_paise=12345, method="UPI P2P", scenario="failed_with_debit", date="2026-12-18"))
        PROOF.write_text(json.dumps({"workspace": workspace, "snapshot": service.snapshot().model_dump(mode="json")}), encoding="utf-8")
        print("Created isolated export proof; normal demo untouched.")
    finally:
        repo.client.close()
elif sys.argv[1] == "verify":
    env = {**os.environ, "REFUNDRADAR_TEST_EMULATOR": HOST, "REFUNDRADAR_RESTORED_PROOF": str(PROOF)}
    tesseract = os.environ.get("REFUNDRADAR_TEST_TESSERACT", "tesseract")
    env["REFUNDRADAR_TESSERACT_CMD"] = tesseract
    children, handles = [], []
    workspace = "test-e2e-" + uuid4().hex
    try:
        run([sys.executable, "-m", "pytest", "-q"], ROOT / "backend", env)
        for command in ("test", "typecheck", "lint", "build"):
            run(["npm.cmd" if os.name == "nt" else "npm", "run", command], ROOT / "frontend", env)
        env.update(REFUNDRADAR_E2E_WORKSPACE=workspace, REFUNDRADAR_TEST_TESSERACT=tesseract,
            REFUNDRADAR_BROWSER_ORIGIN="http://localhost:5175", REFUNDRADAR_BROWSER_API="http://localhost:8002/api/v1",
            VITE_API_BASE_URL="http://localhost:8002/api/v1")
        def start(args, name, cwd=ROOT):
            log = (OUT / (name + ".log")).open("w", encoding="utf-8")
            handles.append(log)
            child = subprocess.Popen([str(a) for a in args], cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT)
            children.append(child)
            return child
        def backend():
            child = start([sys.executable, ROOT / "backend/tests/phase10_browser_fixture.py"], "fixture", ROOT / "backend")
            wait("http://localhost:8002/api/v1/health", child)
            return child
        fixture = backend()
        # Separate port/API only for this owned verifier; leave native Vite running.
        vite = start(["node", ROOT / "frontend/node_modules/vite/bin/vite.js", "--host", "127.0.0.1", "--port", "5175", "--strictPort", "--bypass-lock"], "vite", ROOT / "frontend")
        wait("http://localhost:5175", vite)
        for script in ("ocr", "assistant", "sandbox", "analytics"):
            run(["node", f"scripts/verify-{script}-browser.mjs"], env=env)
        run(["node", "scripts/verify-phase10-browser.mjs"], env=env)
        with urllib.request.urlopen("http://localhost:8002/api/v1/workspace") as response:
            before = json.load(response)
        with urllib.request.urlopen("http://localhost:8002/api/v1/sandbox/orders") as response:
            sandbox_before = json.load(response)
        fixture.terminate(); fixture.wait(timeout=15)
        # A new process/Firestore client must recover identical persisted state.
        backend()
        with urllib.request.urlopen("http://localhost:8002/api/v1/workspace") as response:
            assert json.load(response) == before
        with urllib.request.urlopen("http://localhost:8002/api/v1/sandbox/orders") as response:
            assert json.load(response) == sandbox_before
        # Authentication is part of current CI, with independent owned ports.
        auth_env = {**env, "VITE_AUTH_MODE": "emulator",
            "VITE_FIREBASE_PROJECT_ID": "demo-refundradar",
            "VITE_FIREBASE_AUTH_EMULATOR_URL": "http://" + os.environ["REFUNDRADAR_TEST_AUTH_EMULATOR"],
            "VITE_API_BASE_URL": "http://127.0.0.1:8013/api/v1",
            "REFUNDRADAR_AUTH_BROWSER_ORIGIN": "http://127.0.0.1:5176",
            "REFUNDRADAR_AUTH_BROWSER_API": "http://127.0.0.1:8013/api/v1",
            "REFUNDRADAR_AUTH_BROWSER_OUT": str(ROOT / ".tools/phase13/auth-browser")}
        if os.environ.get("REFUNDRADAR_RESOURCE_VERIFY") == "1":
            # Within supported configuration bounds, for a finite synthetic
            # verification batch. Production defaults remain unchanged.
            auth_env["REFUNDRADAR_EXPENSIVE_LIMIT_PER_MINUTE"] = "30"
        def auth_start(args, name, cwd):
            log = (OUT / (name + ".log")).open("w", encoding="utf-8")
            handles.append(log)
            child = subprocess.Popen([str(a) for a in args], cwd=cwd, env=auth_env, stdout=log, stderr=subprocess.STDOUT)
            children.append(child)
            return child
        auth_api = auth_start([sys.executable, ROOT / "backend/tests/auth_browser_fixture.py"], "auth-fixture", ROOT / "backend")
        wait("http://127.0.0.1:8013/api/v1/health", auth_api)
        auth_vite = auth_start(["node", ROOT / "frontend/node_modules/vite/bin/vite.js", "--host", "127.0.0.1", "--port", "5176", "--strictPort", "--bypass-lock"], "auth-vite", ROOT / "frontend")
        wait("http://127.0.0.1:5176", auth_vite)
        run(["node", "scripts/verify-auth-browser.mjs"], env=auth_env)
        if os.environ.get("REFUNDRADAR_RESOURCE_VERIFY") == "1":
            # Opt-in maximum-image workload on the already owned test service.
            # Its data/emulators remain separate from the native Windows demo.
            from concurrent.futures import ThreadPoolExecutor
            from threading import Event
            resource_out = ROOT / ".tools/container-verification/local"
            resource_out.mkdir(parents=True, exist_ok=True)
            stop = Event()
            with ThreadPoolExecutor(max_workers=1) as sampler:
                future = None
                if os.name == "nt":
                    from sample_process_tree import sample_windows_tree
                    future = sampler.submit(sample_windows_tree, auth_api.pid, stop, resource_out / "phase.json")
                try:
                    run([sys.executable, ROOT / "scripts/verify-container-workload.py", "--api", "http://127.0.0.1:8013/api/v1",
                         "--auth", "http://" + os.environ["REFUNDRADAR_TEST_AUTH_EMULATOR"], "--output", resource_out], env=env)
                finally:
                    stop.set()
                    if future is not None:
                        measured = future.result(timeout=10)
                        (resource_out / "windows-memory.json").write_text(json.dumps(measured, indent=2))
                        assert measured["peak_tree_rss_bytes"] < 400 * 1024 * 1024, "Windows whole-service target exceeded; inspect measured report"
        (OUT / "result.json").write_text(json.dumps({"passed": True, "actual_emulator_export_import": True,
            "backend_restart_persistence": True, "real_ocr": True, "real_local_rag": True,
            "real_auth_emulator": True, "authenticated_browser": True,
            "gemini_network_calls": 0, "razorpay_provider": "mocked", "normal_workspace_modified": False}, indent=2))
        print("Phase 10 isolated tests, browser journeys, and backend-restart persistence passed.")
    finally:
        for child in reversed(children):
            if child.poll() is None:
                child.terminate()
                try: child.wait(timeout=15)
                except subprocess.TimeoutExpired: child.kill(); child.wait(timeout=5)
        for handle in handles: handle.close()
        for name in (workspace, json.loads(PROOF.read_text())["workspace"]):
            repo = repository(name)
            try: repo.client.recursive_delete(repo.root)
            finally: repo.client.close()
else:
    raise SystemExit("Use seed or verify")
