"""Firebase identity boundary. Emulator acceptance is an explicit local-only mode."""
from contextvars import ContextVar
from dataclasses import dataclass
from threading import Lock
import hashlib
import os
import time
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse


@dataclass(frozen=True)
class Principal:
    uid: str
    admin: bool = False


principal: ContextVar[Principal | None] = ContextVar("principal", default=None)


def workspace_id(uid):
    return "u-" + hashlib.sha256(uid.encode()).hexdigest()


class FirebaseVerifier:
    def __init__(self, settings):
        import firebase_admin
        self.settings = settings
        self.lock = Lock()
        # Only the emulator-mode process may opt into unsigned emulator tokens.
        if settings.auth_mode == "emulator":
            existing = os.getenv("FIREBASE_AUTH_EMULATOR_HOST")
            if existing and existing != settings.auth_emulator_host:
                raise ValueError("Conflicting Auth emulator endpoint.")
            os.environ["FIREBASE_AUTH_EMULATOR_HOST"] = settings.auth_emulator_host
        elif os.getenv("FIREBASE_AUTH_EMULATOR_HOST"):
            raise ValueError("Emulator tokens are forbidden in hosted mode.")
        credential = None
        if settings.auth_mode == "emulator":
            from firebase_admin import credentials
            from google.auth.credentials import AnonymousCredentials
            class EmulatorCredential(credentials.Base):
                def get_credential(self):
                    return AnonymousCredentials()
            credential = EmulatorCredential()
        elif settings.google_service_account_json.get_secret_value():
            from firebase_admin import credentials
            from app.core.cloud_credentials import server_credentials
            cloud = server_credentials(settings)
            class ServerCredential(credentials.Base):
                def get_credential(self):
                    return cloud
            credential = ServerCredential()
        self.app = firebase_admin.initialize_app(credential=credential, options={"projectId": settings.auth_project}, name="refundradar-" + os.urandom(12).hex())

    def __call__(self, token):
        from firebase_admin import auth
        if self.settings.auth_mode == "firebase" and os.getenv("FIREBASE_AUTH_EMULATOR_HOST"):
            raise ValueError("Emulator verification is forbidden in hosted mode.")
        claims = auth.verify_id_token(token, app=self.app, check_revoked=True, clock_skew_seconds=0)
        # The SDK deliberately skips timestamp verification for emulator tokens.
        # Apply the same expiry boundary locally; never decode tokens ourselves.
        now = time.time()
        if type(claims.get("exp")) not in {int, float} or type(claims.get("iat")) not in {int, float} or claims["exp"] <= now or claims["iat"] > now or claims["exp"] <= claims["iat"]:
            raise ValueError("Expired or invalid token timestamps")
        uid = claims.get("uid")
        if not isinstance(uid, str) or not 1 <= len(uid) <= 128:
            raise ValueError("Invalid identity")
        return Principal(uid, claims.get("refundradar_admin") is True)


class AuthBoundary:
    def __init__(self, app, settings, verifier, repository):
        self.app, self.settings, self.verifier = app, settings, verifier
        self.repository = repository
        self.lock, self.buckets = Lock(), {}

    def limited(self, key, limit):
        minute = int(time.time() // 60)
        with self.lock:
            if len(self.buckets) > 4096:
                self.buckets = {k: v for k, v in self.buckets.items() if v[0] == minute}
            if key not in self.buckets and len(self.buckets) >= 8192:
                return True
            previous, count = self.buckets.get(key, (minute, 0))
            count = count + 1 if previous == minute else 1
            self.buckets[key] = (minute, count)
            return count > limit

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] == "OPTIONS":
            return await self.app(scope, receive, send)
        path = scope["path"].rstrip("/")
        async def deny(status, code, message):
            response = JSONResponse({"error": {"code": code, "message": message, "details": []}}, status_code=status, headers={"Cache-Control": "no-store", **({"WWW-Authenticate": "Bearer"} if status == 401 else {}), **({"Retry-After": "60"} if status == 429 else {})})
            await response(scope, receive, send)
        # IP is the socket peer, never an untrusted forwarded header.
        peer = (scope.get("client") or ("unknown",))[0]
        if self.limited(("ip", peer), self.settings.request_limit_per_minute * 3):
            return await deny(429, "rate_limit", "Too many requests. Try again shortly.")
        public = path in {"/api/v1/health", "/api/v1/info"} or path.startswith("/api/v1/analytics/")
        webhook = path == "/api/v1/sandbox/webhooks/razorpay" and scope["method"] == "POST"
        if public or webhook:
            return await self.app(scope, receive, send)
        header = dict(scope.get("headers", [])).get(b"authorization", b"")
        if not header.startswith(b"Bearer ") or len(header) > 8192:
            return await deny(401, "authentication_required", "Sign in to access your workspace.")
        try:
            user = await run_in_threadpool(self.verifier, header[7:].decode("ascii"))
        except Exception:
            return await deny(401, "invalid_credentials", "Your session expired or is invalid. Sign in again.")
        if self.limited(("uid", user.uid), self.settings.request_limit_per_minute):
            return await deny(429, "rate_limit", "Too many requests. Try again shortly.")
        if path in {"/api/v1/ocr/extract", "/api/v1/assistant/ask"} or (scope["method"] == "POST" and path.startswith("/api/v1/sandbox/orders")):
            if self.limited(("expensive", user.uid), self.settings.expensive_limit_per_minute) or self.limited(("expensive-global",), self.settings.expensive_limit_per_minute * 2):
                return await deny(429, "rate_limit", "Processing limit reached. Try again shortly.")
        if path in {"/api/v1/demo/reset", "/api/v1/sandbox/webhooks/replay"} and not user.admin:
            return await deny(403, "admin_required", "This operation requires workspace administrator permission.")
        token = principal.set(user)
        scope.setdefault("state", {})["principal"] = user
        try:
            if scope["method"] == "POST":
                from app.services.errors import DomainError
                try:
                    await run_in_threadpool(self.repository.quota, "writes:" + user.uid, self.settings.request_limit_per_minute)
                    if path in {"/api/v1/ocr/extract", "/api/v1/assistant/ask"} or path.startswith("/api/v1/sandbox/orders"):
                        await run_in_threadpool(self.repository.quota, "expensive:" + user.uid, self.settings.expensive_limit_per_minute)
                        await run_in_threadpool(self.repository.quota, "expensive-global", self.settings.expensive_limit_per_minute * 2)
                except DomainError as error:
                    return await deny(error.status_code, error.code, error.message)
                except Exception:
                    return await deny(503, "protection_unavailable", "Workspace protection is unavailable. Try again later.")
            async def private_send(message):
                if message["type"] == "http.response.start":
                    message = {**message, "headers": [*message.get("headers", []), (b"cache-control", b"no-store")]}
                await send(message)
            await self.app(scope, receive, private_send)
        finally:
            principal.reset(token)
