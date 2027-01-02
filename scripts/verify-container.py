"""Actual Linux Docker/cgroup gate. No image push, deployment or cloud calls."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from uuid import uuid4
import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / ".tools/container-verification"
LIMIT = 400 * 1024 * 1024


def validate_memory(values):
    assert values["memory.max"] == LIMIT and values["memory.swap.max"] == 0
    assert values["memory.peak"] < LIMIT, "Container exceeded the 400 MiB target"
    assert all(values["events"].get(key, 0) == 0 for key in ("max", "oom", "oom_kill")), "Memory pressure/OOM occurred; a capped peak alone is not a pass"


def docker(*args):
    return subprocess.check_output(["docker", *args], text=True, timeout=180).strip()


def verify_browser(api):
    """Real frontend browser journeys against THIS constrained backend image."""
    origin = "http://127.0.0.1:5173"
    folder = OUT / "browser"
    folder.mkdir(exist_ok=True)
    env = {**os.environ, "VITE_AUTH_MODE": "emulator", "VITE_FIREBASE_PROJECT_ID": "demo-refundradar",
           "VITE_FIREBASE_AUTH_EMULATOR_URL": "http://127.0.0.1:9199", "VITE_API_BASE_URL": api,
           "REFUNDRADAR_AUTH_BROWSER_ORIGIN": origin, "REFUNDRADAR_AUTH_BROWSER_API": api,
           "REFUNDRADAR_AUTH_BROWSER_OUT": str(folder), "REFUNDRADAR_BROWSER_CHANNEL": "chromium"}
    with (OUT / "vite.log").open("w") as log:
        vite = subprocess.Popen(["node", ROOT / "frontend/node_modules/vite/bin/vite.js", "--host", "127.0.0.1",
                                 "--port", "5173", "--strictPort"], cwd=ROOT / "frontend", env=env,
                                stdout=log, stderr=subprocess.STDOUT)
        try:
            for _ in range(120):
                assert vite.poll() is None, "Owned container-browser Vite exited"
                try:
                    if requests.get(origin, timeout=1).status_code == 200:
                        break
                except requests.RequestException:
                    pass
                time.sleep(.25)
            else:
                raise AssertionError("Owned frontend did not become ready")
            subprocess.run(["node", "scripts/verify-auth-browser.mjs"], cwd=ROOT, env=env, check=True, timeout=180)
            value = json.loads((folder / "result.json").read_text())
            assert value.get("passed") and not value["pageErrors"] and not value["networkFailures"]
            return {"passed": True, "backend": "actual constrained Docker image", "checks": value["checks"],
                    "screenshots": len(value["screenshots"]), "page_errors": 0, "network_failures": 0}
        finally:
            vite.terminate()
            try:
                vite.wait(timeout=10)
            except subprocess.TimeoutExpired:
                vite.kill()
                vite.wait(timeout=5)


def main():
    assert sys.platform == "linux", "Linux Docker and cgroup v2 are required; Windows RSS is not a substitute"
    assert os.environ.get("REFUNDRADAR_TEST_EMULATOR") == "127.0.0.1:8180"
    assert os.environ.get("REFUNDRADAR_TEST_AUTH_EMULATOR") == "127.0.0.1:9199"
    OUT.mkdir(parents=True, exist_ok=True)
    name = "rr-verify-" + uuid4().hex
    image = "refundradar-backend:verification"
    api = "http://127.0.0.1:8079/api/v1"
    report = {"passed": False, "memory_limit_bytes": LIMIT, "cpu_limit": 1, "phases": [], "cloud_resources": False}
    owned = False
    def metrics():
        values = {metric: int(docker("exec", name, "cat", "/sys/fs/cgroup/" + metric))
                  for metric in ("memory.current", "memory.peak", "memory.max", "memory.swap.max")}
        events = dict(row.split() for row in docker("exec", name, "cat", "/sys/fs/cgroup/memory.events").splitlines())
        values["events"] = {key: int(value) for key, value in events.items()}
        return values
    try:
        image_bytes = int(docker("image", "inspect", image, "--format", "{{.Size}}"))
        report["image_bytes"] = image_bytes
        report["image_id"] = docker("image", "inspect", image, "--format", "{{.Id}}")
        assert image_bytes < 4_000_000_000, "Image exceeds conservative decimal 4 GB limit"
        # An anonymous REST probe is subject to the intentional deny-all rules:
        # 403 proves transport readiness, not database authorization. The real
        # server SDK read/write/ownership checks below remain mandatory.
        probe = requests.get("http://127.0.0.1:8180/v1/projects/demo-refundradar/databases/(default)/documents/workspaces/test-container-readiness", timeout=20)
        report["emulator_readiness_status"] = probe.status_code
        assert probe.status_code in {200, 403, 404}, "Owned Firestore emulator is not ready"
        env = {
            "PORT": "8079", "REFUNDRADAR_ENVIRONMENT": "test", "REFUNDRADAR_AUTH_MODE": "emulator",
            "REFUNDRADAR_STORAGE_MODE": "firestore", "REFUNDRADAR_FIRESTORE_EMULATOR_HOST": "127.0.0.1:8180",
            "REFUNDRADAR_AUTH_EMULATOR_HOST": "127.0.0.1:9199", "REFUNDRADAR_TESSERACT_CMD": "tesseract",
            "REFUNDRADAR_EXPENSIVE_LIMIT_PER_MINUTE": "30", "REFUNDRADAR_GEMINI_ENABLED": "false",
            "REFUNDRADAR_RAZORPAY_ENABLED": "false", "HF_HUB_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1",
        }
        options = ["run", "--detach", "--name", name, "--network", "host", "--memory", str(LIMIT),
                   "--memory-swap", str(LIMIT), "--cpus", "1", "--pids-limit", "128", "--read-only",
                   "--tmpfs", "/tmp:rw,noexec,nosuid,size=134217728,mode=1777"]
        for key, value in env.items():
            options.extend(["--env", key + "=" + value])
        started = time.perf_counter()
        docker(*options, image)
        owned = True

        def ready():
            for _ in range(240):
                state = json.loads(docker("inspect", name, "--format", "{{json .State}}"))
                assert state["Running"] and not state["OOMKilled"], "Backend container exited or was OOM killed"
                try:
                    if requests.get(api + "/health", timeout=1).status_code == 200:
                        return
                except requests.RequestException:
                    pass
                time.sleep(.25)
            raise AssertionError("Dynamic PORT health did not become ready within 60 seconds")

        def checkpoint(label):
            values = metrics()
            report["phases"].append({"phase": label, **values})
            validate_memory(values)

        ready()
        report["cold_start_seconds"] = round(time.perf_counter() - started, 3)
        checkpoint("cold_health")
        version = docker("exec", name, "tesseract", "--version").splitlines()[0]
        assert "5.5.7" in version, "Pinned upstream OCR security fixes are required"
        assert "eng" in docker("exec", name, "tesseract", "--list-langs").splitlines()
        assert int(docker("exec", name, "id", "-u")) != 0
        docker("exec", name, "python", "-c", "import importlib.util,onnxruntime,faiss; assert importlib.util.find_spec('torch') is None; assert importlib.util.find_spec('sentence_transformers') is None")
        docker("exec", name, "python", "-c", "import importlib.util,sys,PIL; assert sys.version_info[:3] == (3,14,11); assert PIL.__version__ == '13.1.0'; assert importlib.util.find_spec('pip') is None; assert importlib.util.find_spec('ensurepip') is None")
        report["tesseract_version"] = version
        checkpoint("native_runtime_smoke")

        def restart():
            start = time.perf_counter()
            docker("restart", name)
            ready()
            report["restart_ready_seconds"] = round(time.perf_counter() - start, 3)

        spec = importlib.util.spec_from_file_location("container_workload", ROOT / "scripts/verify-container-workload.py")
        workload = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(workload)
        report["workload"] = workload.verify(api, "http://127.0.0.1:9199", OUT / "workload", checkpoint, restart)
        # A final fresh-process evaluation also checks all 15 retrieval cases and
        # the original OCR strategies inside the constrained production image.
        docker("exec", name, "python", "scripts/evaluate_rag.py", "--output", "/tmp/rag-evaluation.json")
        report["rag_evaluation"] = json.loads(docker("exec", name, "cat", "/tmp/rag-evaluation.json"))["summary"]
        assert report["rag_evaluation"]["hit_at_1"] >= .9 and report["rag_evaluation"]["recall_at_4"] == 1
        checkpoint("separate_process_rag_evaluation")
        docker("exec", name, "python", "scripts/evaluate_ocr.py", "--output", "/tmp/ocr-evaluation.json")
        report["ocr_strategies"] = json.loads(docker("exec", name, "cat", "/tmp/ocr-evaluation.json"))["summary"]
        for strategy, baseline in (("original", 34), ("contrast", 35), ("threshold", 35), ("auto", 35)):
            assert report["ocr_strategies"][strategy]["correct"] >= baseline
            assert report["ocr_strategies"][strategy]["incorrect"] == 0 and report["ocr_strategies"][strategy]["false_positives"] == 0
        checkpoint("separate_process_ocr_evaluation")
        report["browser"] = verify_browser(api)
        checkpoint("actual_container_browser")
        report["peak_container_bytes"] = max(row["memory.peak"] for row in report["phases"])
        report["passed"] = True
    finally:
        if owned:
            # Collect only this job's synthetic logs and container state.
            logs = subprocess.run(["docker", "logs", name], capture_output=True, text=True, timeout=30)
            (OUT / "backend.log").write_text(logs.stdout + logs.stderr, encoding="utf-8")
            report["final_state"] = json.loads(docker("inspect", name, "--format", "{{json .State}}"))
            if report["final_state"]["Running"]:
                report["final_memory"] = metrics()
                report["peak_container_bytes"] = max([row["memory.peak"] for row in report["phases"]] + [report["final_memory"]["memory.peak"]])
                try:
                    validate_memory(report["final_memory"])
                except AssertionError:
                    report.update(passed=False, final_memory_gate_failed=True)
            else:
                report["passed"] = False
            docker("rm", "--force", name)
        (OUT / "result.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    assert report["passed"], "Container verification failed; inspect the synthetic evidence report"
    print(json.dumps({key: report[key] for key in ("passed", "image_bytes", "peak_container_bytes", "cold_start_seconds")}))


if __name__ == "__main__":
    main()
