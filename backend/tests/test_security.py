from io import BytesIO
import logging
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from pydantic import ValidationError
from app.core.config import Settings
from app.main import create_app
from app.services.ocr import worker_environment
from app.services.ocr_pipeline import decode_image
from app.services.errors import DomainError


@pytest.fixture
def client():
    return TestClient(create_app(Settings(_env_file=None, storage_mode="memory", environment="test")))


def test_untrusted_host_cannot_read_workspace(client):
    assert client.get("/api/v1/workspace", headers={"Host": "untrusted.example"}).status_code == 400
    assert client.get("/api/v1/health", headers={"Host": "localhost:8000"}).status_code == 200


def test_testserver_host_is_not_enabled_in_normal_app():
    app = create_app(Settings(_env_file=None, storage_mode="memory", environment="local"))
    assert TestClient(app).get("/api/v1/health").status_code == 400
    assert TestClient(app, base_url="http://localhost").get("/api/v1/health").status_code == 200


@pytest.mark.parametrize("origin", ["https://untrusted.example", "null", "http://localhost:9999"])
def test_untrusted_simple_post_rejected_before_mutation(client, origin):
    before = client.get("/api/v1/workspace").json()
    response = client.post("/api/v1/demo/reset", json={"operation_id": str(uuid4())}, headers={"Origin": origin})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "untrusted_origin"
    assert client.get("/api/v1/workspace").json() == before


def test_configured_origin_and_programmatic_clients_work(client):
    response = client.post("/api/v1/demo/reset", json={"operation_id": str(uuid4())}, headers={"Origin": "http://localhost:5173"})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert client.post("/api/v1/demo/reset", json={"operation_id": str(uuid4())}).status_code == 200
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["referrer-policy"] == "no-referrer"


@pytest.mark.parametrize("origin", ["https://external.example", "http://localhost:5173/path", "http://user:pass@localhost:5173", "http://localhost:70000"])
def test_remote_or_malformed_cors_configuration_rejected(origin):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, storage_mode="memory", cors_origins=[origin])


def test_json_body_limits_declared_and_streamed(client):
    assert client.post("/api/v1/demo/reset", content=b"x" * 262145).status_code == 413
    streamed = client.post("/api/v1/demo/reset", content=iter([b"x" * 160000, b"x" * 160000]), headers={"Content-Type": "application/json"})
    assert streamed.status_code == 413


def test_ocr_worker_does_not_inherit_provider_or_cloud_secrets(monkeypatch):
    for name in ("REFUNDRADAR_GEMINI_API_KEY", "REFUNDRADAR_RAZORPAY_TEST_KEY_SECRET", "GOOGLE_APPLICATION_CREDENTIALS", "AWS_SECRET_ACCESS_KEY"):
        monkeypatch.setenv(name, "synthetic-private-marker")
    monkeypatch.setenv("TESSDATA_PREFIX", "synthetic-local-traineddata")
    safe = worker_environment()
    assert all("synthetic-private-marker" != value for value in safe.values())
    assert safe["TESSDATA_PREFIX"] == "synthetic-local-traineddata"
    assert safe["OMP_THREAD_LIMIT"] == "1"


def test_pillow_advisory_tiff_path_is_not_an_accepted_upload():
    image = Image.new("I", (100, 100))
    output = BytesIO(); image.save(output, format="TIFF")
    with pytest.raises(DomainError) as error:
        decode_image(output.getvalue())
    assert error.value.code == "image_format" and error.value.status_code == 415


def test_unexpected_errors_never_log_exception_contents(caplog):
    app = create_app(Settings(_env_file=None, storage_mode="memory", environment="test"))
    @app.get("/test-error")
    def broken():
        raise RuntimeError("synthetic-private-content-must-not-be-logged")
    with caplog.at_level(logging.ERROR):
        # Default propagation catches a regression where ServerErrorMiddleware
        # rethrows the private error for Uvicorn to log after sending a safe 500.
        response = TestClient(app, raise_server_exceptions=True).get("/test-error")
    assert response.status_code == 500
    assert "synthetic-private-content-must-not-be-logged" not in caplog.text
    assert "synthetic-private-content-must-not-be-logged" not in response.text
    assert "RuntimeError" in caplog.text
