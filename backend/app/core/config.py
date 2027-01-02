from pathlib import Path
import re
from urllib.parse import urlsplit
from typing import Literal
from pydantic import model_validator, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="REFUNDRADAR_",
        env_file=Path(__file__).resolve().parents[2] / ".env",
        extra="ignore",
        hide_input_in_errors=True,
    )
    app_name: str = "RefundRadar"
    environment: str = "local"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    storage_mode: Literal["memory", "firestore", "cloud"] = "firestore"
    auth_mode: Literal["local", "emulator", "firebase"] = "local"
    auth_project: str = "demo-refundradar"
    google_service_account_json: SecretStr = SecretStr("")
    auth_emulator_host: str = "127.0.0.1:9099"
    allowed_hosts: list[str] = ["localhost", "127.0.0.1", "[::1]"]
    request_limit_per_minute: int = Field(default=120, ge=1, le=1000)
    expensive_limit_per_minute: int = Field(default=6, ge=1, le=30)
    firestore_emulator_host: str | None = None
    firestore_project: str = "demo-refundradar"
    firestore_workspace: str = "demo"
    tesseract_cmd: str = "../.tools/tesseract/tesseract.exe"
    ocr_timeout_seconds: int = Field(default=12, ge=2, le=30)
    gemini_api_key: SecretStr = SecretStr("")
    gemini_enabled: bool = False
    gemini_free_tier_confirmed: bool = False
    gemini_model: Literal["gemini-3.1-flash-lite", "gemini-2.5-flash-lite"] = "gemini-3.1-flash-lite"
    gemini_timeout_seconds: int = Field(default=15, ge=3, le=30)
    rag_top_k: int = Field(default=4, ge=1, le=6)
    rag_min_score: float = Field(default=0.28, ge=0, le=1)
    razorpay_enabled: bool = False
    razorpay_test_key_id: str = ""
    razorpay_test_key_secret: SecretStr = SecretStr("")
    razorpay_webhook_secret: SecretStr = SecretStr("")

    @model_validator(mode="after")
    def test_gateway_only(self):
        if self.razorpay_test_key_id and not re.fullmatch(r"rzp_test_[A-Za-z0-9]{8,40}", self.razorpay_test_key_id):
            raise ValueError("Only Razorpay rzp_test_ credentials are allowed.")
        if self.razorpay_enabled and not (self.razorpay_test_key_id and self.razorpay_test_key_secret.get_secret_value() and len(self.razorpay_webhook_secret.get_secret_value()) >= 24):
            raise ValueError("Enabled sandbox requires test credentials and a separate webhook secret of at least 24 characters.")
        return self

    @model_validator(mode="after")
    def local_database_only(self):
        import os
        hosted = self.auth_mode == "firebase"
        if self.google_service_account_json.get_secret_value() and not hosted:
            raise ValueError("Server service-account configuration is hosted-only; emulators never use cloud credentials.")
        if any(os.getenv(k) for k in ("K_SERVICE", "VERCEL", "RAILWAY_ENVIRONMENT_ID", "RAILWAY_PROJECT_ID")) and not hosted:
            raise ValueError("Hosting platforms require explicit Firebase authentication.")
        if hosted:
            if self.storage_mode != "cloud" or self.firestore_emulator_host or any(os.getenv(k) for k in ("FIRESTORE_EMULATOR_HOST", "FIREBASE_AUTH_EMULATOR_HOST")):
                raise ValueError("Hosted authentication requires cloud storage without emulator variables.")
            if not re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]", self.auth_project) or self.auth_project.startswith("demo-") or self.firestore_project != self.auth_project:
                raise ValueError("Hosted authentication and Firestore require the same explicit real project.")
            if not self.cors_origins or not self.allowed_hosts or any(not re.fullmatch(r"[a-zA-Z0-9.-]+", h) or h in {"localhost", "127.0.0.1"} for h in self.allowed_hosts):
                raise ValueError("Hosted mode requires explicit public hosts and frontend origins.")
        elif self.storage_mode == "cloud" or self.firestore_project != "demo-refundradar":
            raise ValueError("Local modes only permit demo-refundradar emulator storage.")
        if not hosted and any(h not in {"localhost", "127.0.0.1", "[::1]"} for h in self.allowed_hosts):
            raise ValueError("Local authentication modes require loopback hosts.")
        if self.auth_mode == "emulator":
            if self.auth_project != "demo-refundradar" or not re.fullmatch(r"127\.0\.0\.1:[0-9]{2,5}", self.auth_emulator_host) or not 1 <= int(self.auth_emulator_host.split(":")[1]) <= 65535:
                raise ValueError("Auth emulator requires the demo project and an explicit loopback port.")
            if self.storage_mode == "memory" and self.environment != "test":
                raise ValueError("Authenticated memory storage is test-only.")
        for origin in self.cors_origins:
            try:
                parsed = urlsplit(origin)
                if parsed.scheme not in ({"https"} if hosted else {"http", "https"}) or (not hosted and parsed.hostname not in {"localhost", "127.0.0.1", "::1"}) or not parsed.hostname or "*" in origin or parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment or (parsed.port is not None and not 1 <= parsed.port <= 65535):
                    raise ValueError("Invalid frontend origin")
            except ValueError:
                raise ValueError("CORS origins must be explicit HTTPS hosted origins or loopback local origins, without paths or credentials.") from None
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", self.firestore_workspace):
            raise ValueError("Workspace must be a simple local document ID.")
        if self.storage_mode == "firestore":
            match = re.fullmatch(
                r"(127\.0\.0\.1|localhost):([0-9]{1,5})",
                self.firestore_emulator_host or "",
            )
            if not match or not 1 <= int(match[2]) <= 65535:
                raise ValueError(
                    "Firestore requires an explicit loopback emulator host:port, without a URL scheme."
                )
            self.firestore_emulator_host = f"127.0.0.1:{match[2]}"
        return self
