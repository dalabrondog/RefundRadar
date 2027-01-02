"""Black-box synthetic resource workload, shared by local and Docker checks.

Requires explicit loopback test emulators. Never reads private .env, real provider
keys, cloud credentials or a normal workspace. Tokens stay in process memory.
"""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
from pathlib import Path
import time
from uuid import uuid4
from urllib.parse import urlsplit
import requests

ROOT = Path(__file__).resolve().parents[1]


def expired_token(token):
    parts = token.split(".")
    body = json.loads(base64.urlsafe_b64decode(parts[1] + "=="))
    body["exp"] = int(time.time()) - 100
    parts[1] = base64.urlsafe_b64encode(json.dumps(body).encode()).decode().rstrip("=")
    return ".".join(parts)


def verify(api, auth, output, checkpoint=lambda _: None, restart=None):
    parsed = urlsplit(api)
    assert parsed.scheme == "http" and parsed.hostname == "127.0.0.1" and parsed.port in {8013, 8079}
    assert parsed.path == "/api/v1" and not any((parsed.username, parsed.password, parsed.query, parsed.fragment))
    assert auth == "http://127.0.0.1:9199", "Only the isolated test Auth Emulator is allowed"
    assert output.resolve().is_relative_to(ROOT / ".tools")
    output.mkdir(parents=True, exist_ok=True)
    report = {"passed": False, "checks": [], "ocr": [], "external_provider_calls": 0}
    accounts = []

    def call(method, path, token=None, expected=200, **kwargs):
        response = requests.request(method, api + path, headers={"Authorization": "Bearer " + token} if token else {}, timeout=45, **kwargs)
        assert response.status_code == expected, f"{method} {path}: HTTP {response.status_code}, expected {expected}"
        return response.json()

    def extract(path, token):
        with path.open("rb") as image:
            return call("POST", "/ocr/extract", token, files={"file": (path.name, image, "application/octet-stream")})

    try:
        call("GET", "/health")
        assert call("GET", "/info")["environment"] == "test"
        call("GET", "/workspace", expected=401)
        for _ in range(2):
            response = requests.post(auth + "/identitytoolkit.googleapis.com/v1/accounts:signUp?key=demo-key",
                json={"email": "container-" + uuid4().hex + "@example.test", "password": "Synthetic-password-12", "returnSecureToken": True}, timeout=15)
            assert response.status_code == 200, "Auth Emulator registration failed"
            accounts.append(response.json())
        a, b = [row["idToken"] for row in accounts]
        call("GET", "/workspace", "synthetic-invalid", expected=401)
        call("GET", "/workspace", expired_token(a), expected=401)
        assert call("GET", "/workspace", b)["transactions"] == []
        body = {"operation_id": str(uuid4()), "reference": "CONTAINER-" + uuid4().hex[:12], "merchant": "Synthetic container test",
                "amount_paise": 12345, "method": "UPI P2P", "scenario": "failed_with_debit", "date": "2026-12-18"}
        tx = call("POST", "/transactions", a, expected=201, json=body)
        call("GET", "/transactions/" + tx["id"], b, expected=404)
        assert call("GET", "/storage", a)["available"]
        report["checks"].append("real emulator registration/token expiry/Firestore/private ownership")
        checkpoint("authenticated_firestore")

        catalog = json.loads((ROOT / "data/phonepe/pulse.json").read_text())
        expected = next(row for row in catalog["aggregates"] if row["year"] == 2026 and row["quarter"] == 3 and row["level"] == "national")
        summary = call("GET", "/analytics/summary?year=2026&quarter=3")
        assert summary["metrics"]["count"] == expected["count"] and summary["metrics"]["value_inr"] == expected["value_inr"]
        del catalog
        status = call("GET", "/ocr/status", a)
        assert status["available"] and "tesseract" in status["version"].lower()
        answer = call("POST", "/assistant/ask", a, json={"question": "UPI beneficiary not credited after debit", "external_consent": False})
        assert answer["passages"] and not answer["external_used"]
        report["checks"].append("real ONNX/FAISS retrieval, Tesseract English and pinned analytics")
        checkpoint("all_subsystems_warm")

        labels = json.loads((ROOT / "data/samples/ocr/labels.json").read_text())
        correct = incorrect = missing = 0
        for case in labels:
            result = extract(ROOT / "data/samples/ocr" / case["file"], a)
            assert result["requires_review"] and not result["persisted"]
            for key, value in case["expected"].items():
                actual = result["fields"][key]["value"]
                correct += actual == value
                missing += actual is None
                incorrect += actual is not None and actual != value
        report["ocr_evaluation"] = {"correct": correct, "incorrect": incorrect, "missing": missing, "labelled": correct + incorrect + missing}
        assert correct >= 35 and incorrect == 0, "OCR accuracy regressed against the 35/43 auto baseline"
        checkpoint("six_layout_ocr_evaluation")

        spec = importlib.util.spec_from_file_location("resource_fixtures", ROOT / "scripts/ocr-resource-fixtures.py")
        fixtures = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fixtures)
        max_files = fixtures.maximum_images(ROOT, output / "inputs")
        failed = next(row["expected"] for row in labels if row["file"] == "failed-upi.png")
        for path in max_files:
            checkpoint("begin_maximum_" + path.stem)
            result = extract(path, a)
            assert result["width"] * result["height"] == 12_000_000 and max(result["width"], result["height"]) <= 5000
            assert all(result["fields"][key]["value"] == value for key, value in failed.items()), "Max-size synthetic OCR lost labelled fields: " + path.name
            report["ocr"].append({"file": path.name, "bytes": path.stat().st_size, "fields_correct": len(failed), "duration_ms": result["duration_ms"]})
            checkpoint("maximum_" + path.stem)
        over_limit = max_files[-1].read_bytes() + b"x"
        call("POST", "/ocr/extract", a, expected=413, files={"file": ("too-large.png", over_limit, "image/png")})
        del over_limit
        checkpoint("oversized_upload_rejected")

        # Use two private users, with no unbounded admission queue. The loser must
        # receive a recoverable processing-busy response, never an internal error.
        def concurrent_ocr(token):
            with max_files[-1].open("rb") as file:
                return requests.post(api + "/ocr/extract", headers={"Authorization": "Bearer " + token}, files={"file": ("synthetic.png", file, "image/png")}, timeout=45)
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(concurrent_ocr, token) for token in (a, b)]
            responses = [future.result() for future in futures]
        report["concurrent_ocr_statuses"] = [{"status": r.status_code, "error": r.json().get("error", {}).get("code")} for r in responses]
        assert sorted(r.status_code for r in responses) == [200, 429]
        assert next(r for r in responses if r.status_code == 429).json()["error"]["code"] == "ocr_busy"
        report["checks"].append("max-size concurrent OCR is bounded, with explicit 429 recovery")
        checkpoint("concurrent_maximum_ocr")

        def concurrent_rag():
            return requests.post(api + "/assistant/ask", headers={"Authorization": "Bearer " + b},
                json={"question": "UPI reversal after debit", "external_consent": False}, timeout=45)
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(concurrent_ocr, a), pool.submit(concurrent_rag)]
            mixed = [future.result() for future in futures]
        assert all(r.status_code in {200, 429} for r in mixed) and any(r.status_code == 200 for r in mixed)
        for response in mixed:
            if response.status_code == 429:
                assert response.json()["error"]["code"] in {"ocr_busy", "processing_busy"}
        assert concurrent_rag().status_code == 200, "Processing budget did not recover"
        report["checks"].append("concurrent OCR/RAG admission and recovery")
        checkpoint("mixed_ocr_rag")

        if restart is not None:
            restart()
            assert call("GET", "/transactions/" + tx["id"], a)["id"] == tx["id"]
            call("GET", "/transactions/" + tx["id"], b, expected=404)
            call("POST", "/assistant/ask", b, json={"question": "ATM cash not dispensed after debit", "external_consent": False})
            report["checks"].append("cold restart preserves identity/data and reloads local models")
            checkpoint("restart_recovery")
        report["passed"] = True
    finally:
        # Owned test users only; the enclosing CI emulator lifetime discards data.
        for account in accounts:
            try:
                response = requests.post(auth + "/identitytoolkit.googleapis.com/v1/accounts:delete?key=demo-key", json={"idToken": account["idToken"]}, timeout=10)
                if response.status_code != 200:
                    report["auth_cleanup_incomplete"] = True
            except requests.RequestException:
                report["auth_cleanup_incomplete"] = True
        (output / "workload.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--api", required=True)
    parser.add_argument("--auth", required=True)
    parser.add_argument("--output", default=str(ROOT / ".tools/container-verification/local"))
    args = parser.parse_args()
    output = Path(args.output)
    def phase(label):
        output.mkdir(parents=True, exist_ok=True)
        (output / "phase.json").write_text(json.dumps({"phase": label}))
    verify(args.api, args.auth, output, checkpoint=phase)
