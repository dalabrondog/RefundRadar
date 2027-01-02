import json
from unittest.mock import Mock
from pydantic import SecretStr, ValidationError
import pytest
from app.core.config import Settings
from app.core.cloud_credentials import server_credentials


def cloud():
    return Settings(_env_file=None, storage_mode="memory").model_copy(update={
        "auth_mode": "firebase", "storage_mode": "cloud", "auth_project": "refundradar-test-project"})


def test_emulator_rejects_sealed_cloud_credentials():
    with pytest.raises(ValidationError, match="hosted-only"):
        Settings(_env_file=None, storage_mode="memory", google_service_account_json="synthetic-test")


def test_absent_sealed_credentials_preserves_standard_adc():
    assert server_credentials(cloud()) is None


@pytest.mark.parametrize("payload", ["not-json", "[]", '{"project_id":"another-project"}'])
def test_bad_cloud_credential_errors_never_echo_configuration(payload):
    settings = cloud().model_copy(update={"google_service_account_json": SecretStr(payload)})
    with pytest.raises(ValueError) as error:
        server_credentials(settings)
    assert payload not in str(error.value)


def test_matching_sealed_project_uses_official_credential_loader(monkeypatch):
    loader = Mock(return_value=object())
    monkeypatch.setattr("app.core.cloud_credentials.service_account.Credentials.from_service_account_info", loader)
    data = {"type": "service_account", "project_id": "refundradar-test-project", "token_uri": "https://oauth2.googleapis.com/token"}
    settings = cloud().model_copy(update={"google_service_account_json": SecretStr(json.dumps(data))})
    assert server_credentials(settings) is loader.return_value
    assert loader.call_args.args[0] == data
