import pytest
from fastapi.testclient import TestClient
from app.core.config import Settings
from app.main import create_app


@pytest.fixture
def client():
    settings = Settings(
        _env_file=None,
        storage_mode="memory",
        app_name="RefundRadar",
        environment="test",
        cors_origins=["http://localhost:5173"],
    )
    with TestClient(create_app(settings)) as client:
        yield client


def test_health(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "RefundRadar"}


def test_info(client):
    response = client.get("/api/v1/info")
    assert response.status_code == 200
    assert response.json() == {
        "name": "RefundRadar",
        "version": "1.0.0",
        "environment": "test",
        "phase": 12,
        "synthetic_data_only": True,
        "public_analytics": True,
    }


def test_allowed_cors(client):
    response = client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_disallowed_cors(client):
    response = client.options(
        "/api/v1/health",
        headers={
            "Origin": "https://example.com",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_environment_configuration(monkeypatch):
    monkeypatch.setenv("REFUNDRADAR_APP_NAME", "Configured name")
    assert Settings(_env_file=None, storage_mode="memory").app_name == "Configured name"
