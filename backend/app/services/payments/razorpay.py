"""Documented Razorpay v1 REST adapter; no live credentials, captures or retries."""
from typing import Protocol
import requests
from app.services.errors import DomainError


class ProviderFailure(DomainError):
    def __init__(self, message, uncertain=False):
        super().__init__("sandbox_provider", message, 503)
        self.uncertain = uncertain


class PaymentProvider(Protocol):
    evidence: str
    def call(self, method: str, path: str, data=None, params=None, headers=None) -> dict: ...


class RazorpayTestProvider:
    evidence = "razorpay_test_api"

    def __init__(self, settings):
        self.settings = settings

    def call(self, method, path, data=None, params=None, headers=None):
        s = self.settings
        if not s.razorpay_enabled or not s.razorpay_test_key_id.startswith("rzp_test_"):
            raise ProviderFailure("Razorpay Test Mode is disabled. Configure private test credentials first.")
        # Routes are internal constants/validated provider IDs, never user URLs.
        if not path.startswith(("orders", "payments", "refunds")) or ".." in path or ":" in path or "?" in path:
            raise ProviderFailure("Unsupported provider route.")
        try:
            with requests.Session() as session:
                session.trust_env = True
                response = session.request(method, "https://api.razorpay.com/v1/" + path, json=data, params=params, headers=headers, auth=(s.razorpay_test_key_id, s.razorpay_test_key_secret.get_secret_value()), timeout=(4, 8), allow_redirects=False)
            if not 200 <= response.status_code < 300:
                raise ProviderFailure("Razorpay test API rejected the request. Check private credentials, quota and provider state; no raw provider error is exposed.", uncertain=method == "POST" and (response.status_code >= 500 or response.status_code == 409))
            result = response.json()
            if not isinstance(result, dict):
                raise ValueError("Invalid entity")
            return result
        except ProviderFailure:
            raise
        except (requests.RequestException, ValueError):
            raise ProviderFailure("Razorpay test API could not confirm the result. Reconcile before retrying; do not submit another refund.", uncertain=method == "POST") from None
