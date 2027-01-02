"""Explicit sealed Railway credential; absent means standard server ADC.

Never called in emulator mode. No key is written to disk or returned to clients.
"""
import json
from google.oauth2 import service_account


def server_credentials(settings):
    value = settings.google_service_account_json.get_secret_value()
    if not value:
        return None
    try:
        if settings.auth_mode != "firebase" or settings.storage_mode != "cloud" or len(value) > 32768:
            raise ValueError()
        data = json.loads(value)
        if data.get("type") != "service_account" or data.get("project_id") != settings.auth_project or data.get("token_uri") != "https://oauth2.googleapis.com/token":
            raise ValueError()
        return service_account.Credentials.from_service_account_info(data, scopes=["https://www.googleapis.com/auth/cloud-platform"])
    except (ValueError, TypeError, AttributeError):
        raise ValueError("Invalid server service-account configuration for the configured Firebase project.") from None
