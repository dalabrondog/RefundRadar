from io import BytesIO
from pathlib import Path
from unittest.mock import Mock
from uuid import uuid4
import os
import subprocess
import pytest
from PIL import Image
from fastapi.testclient import TestClient
import pytesseract
from app.core.config import Settings
from app.main import create_app
from app.models.ocr import OCRLine
from app.services.errors import DomainError
from app.services.ocr import OCRService
from app.services.ocr_parser import extract_fields, paise, dates
from app.services.ocr_pipeline import decode_image, prepare, process, MAX_BYTES


def image_bytes(format_name="PNG", size=(400, 300)):
    buffer = BytesIO()
    Image.new("RGB", size, "white").save(buffer, format_name)
    return buffer.getvalue()


def fields(*text, score=95):
    return extract_fields([OCRLine(text=t, confidence=score) for t in text])


@pytest.mark.parametrize("value,expected", [("1,23,456.78", 12345678), ("1,234,567.89", 123456789), ("0.01", 1), ("1.1", 110), ("0", None), ("-1.00", None), ("1.001", None), ("1,2,3", None), ("1e3", None), ("10000000.01", None)])
def test_paise(value, expected):
    assert paise(value) == expected


def test_structured_fields_and_confidence():
    result = fields("Amount: INR 1,245.50", "Reference: FICTION-6001", "Recipient: Mango Meadow", "Method: UPI P2P", "Date: 2026-12-18", "Time: 2:32 PM", "Payment status: succeeded")
    assert result.amount_paise.value == 124550
    assert result.currency.value == "INR"
    assert result.reference.value == "FICTION-6001"
    assert result.method.value == "UPI P2P"
    assert result.merchant.value == "Mango Meadow"
    assert result.date.value == "2026-12-18"
    assert result.time.value == "14:32:00"
    assert result.payment_status.value == "succeeded"
    assert fields("Amount: INR 100", score=40).amount_paise.state == "low_confidence"


def test_ambiguity_and_no_evidence_inference():
    result = fields("Amount: INR 10.00", "Amount: INR 20.00", "Method: UPI", "Date: 01/02/2026")
    for key in ("amount_paise", "method", "date"):
        assert getattr(result, key).state == "ambiguous"
        assert getattr(result, key).value is None
    assert result.payment_status.state == "missing"
    assert fields("Amount: USD 10.00").amount_paise.value is None
    assert fields("Screenshot says something incomplete").amount_paise.state == "missing"
    assert not dates("2026-02-31")
    assert dates("18 December 2026") == ["2026-12-18"]


@pytest.mark.parametrize("format_name", ["PNG", "JPEG", "WEBP"])
def test_actual_formats(format_name):
    image, actual = decode_image(image_bytes(format_name))
    assert actual == format_name and image.mode == "RGB"
    assert prepare(image, "original").size == image.size
    assert prepare(image, "contrast").mode == "L"
    assert len(set(prepare(image, "threshold").get_flattened_data())) <= 2


@pytest.mark.parametrize("data,status", [(b"not image", 422), (b"x" * (MAX_BYTES + 1), 413), (image_bytes("GIF"), 415), (image_bytes(size=(6000, 100)), 413), (image_bytes(size=(20, 20)), 422), (image_bytes()[:40], 422)])
def test_reject_images(data, status):
    with pytest.raises(DomainError) as error:
        decode_image(data)
    assert error.value.status_code == status


@pytest.mark.parametrize("failure,code", [(RuntimeError("secret timeout"), "ocr_timeout"), (pytesseract.TesseractError(1, "sensitive raw"), "ocr_engine"), (pytesseract.TesseractNotFoundError(), "ocr_unavailable")])
def test_engine_errors_are_safe(monkeypatch, failure, code):
    monkeypatch.setattr(pytesseract, "image_to_data", Mock(side_effect=failure))
    with pytest.raises(DomainError) as error:
        process(image_bytes(), "original", "missing")
    assert error.value.code == code
    assert "sensitive" not in error.value.message and "secret" not in error.value.message


def test_missing_engine():
    service = OCRService(Settings(_env_file=None, storage_mode="memory", tesseract_cmd="does-not-exist.exe"))
    assert not service.status()["available"]
    with pytest.raises(DomainError) as error:
        service.extract(image_bytes())
    assert error.value.status_code == 503


def test_worker_timeout_kills_owned_process_and_releases_slot(monkeypatch):
    service = OCRService(Settings(_env_file=None, storage_mode="memory"))
    child = Mock(pid=123456)
    child.communicate.side_effect = [subprocess.TimeoutExpired("worker", 12), (b"", b"")]
    monkeypatch.setattr(subprocess, "Popen", Mock(return_value=child))
    kill = Mock()
    monkeypatch.setattr(subprocess, "run", kill)
    monkeypatch.setattr("app.services.ocr.os.killpg", kill, raising=False)
    with pytest.raises(DomainError) as error:
        service.extract(image_bytes())
    assert error.value.code == "ocr_timeout"
    assert kill.called
    assert service.slots.acquire(False) and service.slots.acquire(False)
    service.slots.release(); service.slots.release()


def test_concurrency_limit():
    service = OCRService(Settings(_env_file=None, storage_mode="memory"))
    service.slots.acquire(); service.slots.acquire()
    with pytest.raises(DomainError) as error:
        service.extract(image_bytes())
    assert error.value.status_code == 429
    service.slots.release(); service.slots.release()


def test_disagreeing_passes_are_not_selected_as_certain(monkeypatch):
    def output(amount):
        words = ["Amount:", "INR", amount]
        return {"text": words, "conf": [95]*3, "block_num": [1]*3, "par_num": [1]*3, "line_num": [1]*3}
    monkeypatch.setattr(pytesseract, "image_to_data", Mock(side_effect=[output("100.00"), output("700.00")]))
    result = process(image_bytes(), "auto", "tesseract")
    assert result.fields.amount_paise.state == "ambiguous" and result.fields.amount_paise.value is None
    assert result.fields.amount_paise.candidates == [10000, 70000]
    assert result.requires_review and not result.persisted and len(result.attempts) == 2


def test_upload_content_validation_and_no_autosave():
    class DecodeOnly:
        def extract(self, data, strategy):
            decode_image(data)
            raise DomainError("ocr_no_text", "No readable text found.", 422)
    client = TestClient(create_app(Settings(_env_file=None, storage_mode="memory"), ocr_service=DecodeOnly()))
    before = client.get("/api/v1/workspace").json()
    # The name and declared MIME do not grant acceptance.
    response = client.post("/api/v1/ocr/extract", files={"file": ("valid.png", b"not PNG", "image/png")})
    assert response.status_code == 422
    assert client.post("/api/v1/ocr/extract", files={"file": ("wrong.exe", image_bytes(), "application/octet-stream")}).json()["error"]["code"] == "ocr_no_text"
    assert client.post("/api/v1/ocr/extract", files={"file": ("large.png", b"x" * (MAX_BYTES + 65537), "image/png")}).status_code == 413
    assert client.post("/api/v1/ocr/extract", files={"file": ("a.png", image_bytes(), "image/png")}, data={"strategy": "unknown"}).status_code == 422
    assert client.get("/api/v1/workspace").json() == before


def test_confirmed_fields_use_existing_firestore_api():
    host = os.environ.get("REFUNDRADAR_TEST_EMULATOR")
    if not host:
        pytest.skip("Explicit emulator opt-in required")
    from app.db.firestore import FirestoreLedgerRepository
    settings = Settings(_env_file=None, storage_mode="firestore", firestore_emulator_host=host, firestore_workspace="test-ocr-" + uuid4().hex)
    repository = FirestoreLedgerRepository(settings)
    try:
        client = TestClient(create_app(settings, repository))
        draft = fields("Amount: INR 1245.50", "Reference: OCR-CONFIRMED-6001", "Recipient: Mango Meadow", "Method: UPI P2P", "Date: 2026-12-18", "Time: 14:32")
        before = client.get("/api/v1/workspace").json()
        assert len(before["transactions"]) == 12
        payload = {"operation_id": str(uuid4()), "amount_paise": draft.amount_paise.value, "reference": draft.reference.value, "merchant": draft.merchant.value, "method": draft.method.value, "date": draft.date.value, "reported_time": draft.time.value, "scenario": "failed_with_debit", "failure_context": {"failure_scenario": "beneficiary_not_credited", "domestic": True, "customer_fault": False}}
        response = client.post("/api/v1/transactions", json=payload)
        assert response.status_code == 201
        tx = response.json()
        assert tx["amount_paise"] == 124550 and tx["reported_time"] == "14:32:00"
        persisted = repository.root.collection("transactions").document(tx["id"]).get().to_dict()
        assert persisted["reported_time"] == "14:32:00" and persisted["amount_paise"] == 124550
        assert client.post("/api/v1/transactions", json=payload).json() == tx
    finally:
        repository.client.recursive_delete(repository.root)
        repository.client.close()


def test_real_engine_when_available():
    service = OCRService(Settings(storage_mode="memory"))
    if not service.status()["available"]:
        pytest.skip("Tesseract executable/English model not installed")
    path = Path(__file__).resolve().parents[2] / "data/samples/ocr/successful-upi.png"
    result = service.extract(path.read_bytes())
    assert result.text and result.duration_ms > 0 and not result.persisted


def test_real_ocr_reviewed_draft_persists_to_firestore():
    host = os.environ.get("REFUNDRADAR_TEST_EMULATOR")
    if not host:
        pytest.skip("Explicit emulator opt-in required")
    from app.db.firestore import FirestoreLedgerRepository
    settings = Settings(storage_mode="firestore", firestore_emulator_host=host, firestore_workspace="test-real-ocr-" + uuid4().hex)
    service = OCRService(settings)
    if not service.status()["available"]:
        pytest.skip("Tesseract executable/English model not installed")
    repository = FirestoreLedgerRepository(settings)
    try:
        client = TestClient(create_app(settings, repository, ocr_service=service))
        before = client.get("/api/v1/workspace").json()
        path = Path(__file__).resolve().parents[2] / "data/samples/ocr/failed-upi.png"
        response = client.post("/api/v1/ocr/extract", files={"file": (path.name, path.read_bytes(), "image/png")})
        assert response.status_code == 200
        result = response.json()
        assert result["persisted"] is False and result["requires_review"] is True
        assert client.get("/api/v1/workspace").json() == before
        draft = result["fields"]
        assert draft["amount_paise"]["value"] == 209900
        # Explicit human-review simulation: correct amount/reference, declare debit
        # and regulatory facts independently; never copy them from OCR status.
        payload = {"operation_id": str(uuid4()), "amount_paise": 210025, "reference": "REVIEWED-" + uuid4().hex[:12], "merchant": draft["merchant"]["value"], "method": draft["method"]["value"], "date": draft["date"]["value"], "reported_time": draft["time"]["value"], "scenario": "failed_with_debit", "failure_context": {"failure_scenario": "beneficiary_not_credited", "domestic": True, "customer_fault": False}}
        saved = client.post("/api/v1/transactions", json=payload)
        assert saved.status_code == 201
        tx = saved.json()
        stored = repository.root.collection("transactions").document(tx["id"]).get().to_dict()
        assert stored["amount_paise"] == 210025 and stored["reported_time"] == "14:32:00"
        assert "text" not in stored and "image" not in stored
        assert client.post("/api/v1/transactions", json=payload).json() == tx
        reopened = FirestoreLedgerRepository(settings)
        try:
            fresh = TestClient(create_app(settings, reopened))
            assert fresh.get(f'/api/v1/transactions/{tx["id"]}').json() == tx
            assessment = fresh.get(f'/api/v1/regulatory/transactions/{tx["id"]}/evaluation')
            assert assessment.status_code == 200
            assert assessment.json()["eligibility"] == "supported"
        finally:
            reopened.client.close()
    finally:
        repository.client.recursive_delete(repository.root)
        repository.client.close()


def test_streamed_request_limit_without_content_length():
    client = TestClient(create_app(Settings(_env_file=None, storage_mode="memory")))
    header = b'--test\r\nContent-Disposition: form-data; name="file"; filename="big.png"\r\nContent-Type: image/png\r\n\r\n'
    response = client.post("/api/v1/ocr/extract", content=iter([header, b"x" * (MAX_BYTES + 65537), b"\r\n--test--\r\n"]), headers={"Content-Type": "multipart/form-data; boundary=test"})
    assert response.status_code == 413
