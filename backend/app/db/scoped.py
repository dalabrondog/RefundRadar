"""Request-scoped ownership with unchanged transactional repository semantics."""
from contextlib import contextmanager
from functools import lru_cache
from threading import RLock
import hashlib
import hmac
import json
import re
import time
from app.core.auth import principal, Principal, workspace_id
from app.db.repository import InMemoryLedgerRepository
from app.services.errors import DomainError


class UserRepository:
    def __init__(self, settings):
        self.settings = settings
        self.lock = RLock()
        self.client = None
        self.memory = {}  # Test mode only; never a database-error fallback.
        self.routes = {}

    @lru_cache(maxsize=128)
    def for_uid(self, uid):
        from app.db.firestore import FirestoreLedgerRepository
        with self.lock:
            if self.settings.storage_mode == "memory":
                return self.memory.setdefault(uid, InMemoryLedgerRepository())
            settings = self.settings.model_copy(update={"firestore_workspace": ("test-" if self.settings.environment == "test" else "") + workspace_id(uid)})
            repo = FirestoreLedgerRepository(settings, owner_uid=uid, client=self.client)
            self.client = repo.client
            return repo

    def current(self):
        user = principal.get()
        if user is None:
            raise DomainError("authentication_required", "Sign in to access your workspace.", 401)
        return self.for_uid(user.uid)

    def run(self, operation):
        return self.current().run(operation)

    def unit_of_work(self):
        return self.current().unit_of_work()

    def check(self):
        self.run(lambda state: None)

    def receipt(self, operation):
        user = principal.get()
        if user is None:
            raise DomainError("authentication_required", "Sign in first.", 401)
        return "rr_" + hashlib.sha256((user.uid + ":" + operation).encode()).hexdigest()[:32]

    def register_order(self, receipt):
        # Durable owner routing BEFORE external POST, outside replayable callbacks.
        user = principal.get()
        if user is None:
            raise DomainError("authentication_required", "Sign in first.", 401)
        self.current()
        data = {"owner_uid": user.uid, "synthetic_only": True}
        if self.client is None:
            self.routes[receipt] = data
        else:
            self.client.collection("sandbox_routes").document(receipt).set(data, timeout=10)

    @contextmanager
    def webhook_context(self, raw, signature, provider):
        # Authenticate bytes before parsing or making provider/database requests.
        secret = self.settings.razorpay_webhook_secret.get_secret_value()
        if not secret or len(raw) > 262144 or not isinstance(signature, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", signature) or not hmac.compare_digest(hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest(), signature.lower()):
            raise DomainError("invalid_signature", "Webhook signature is invalid.", 400)
        try:
            payload = json.loads(raw)["payload"]
            payment = payload.get("payment", {}).get("entity")
            if not payment:
                pid = payload["refund"]["entity"]["payment_id"]
                if not re.fullmatch(r"pay_[A-Za-z0-9]{1,80}", pid):
                    raise ValueError()
                payment = provider.call("GET", "payments/" + pid)
            oid = payment["order_id"]
            if not re.fullmatch(r"order_[A-Za-z0-9]{1,80}", oid):
                raise ValueError()
            receipt = provider.call("GET", "orders/" + oid)["receipt"]
            if not re.fullmatch(r"rr_[a-f0-9]{32}", receipt):
                raise ValueError()
        except (KeyError, ValueError, TypeError):
            raise DomainError("invalid_webhook", "Unsupported webhook payload.", 422) from None
        if self.settings.storage_mode != "memory" and self.client is None:
            # A fresh instance must resolve durable routes without loading any ledger.
            from app.db.firestore import FirestoreLedgerRepository
            bootstrap = FirestoreLedgerRepository(self.settings, owner_uid="routing-only")
            self.client = bootstrap.client
        route = self.routes.get(receipt) if self.client is None else self.client.collection("sandbox_routes").document(receipt).get(timeout=10).to_dict()
        if not route or not isinstance(route.get("owner_uid"), str):
            raise DomainError("sandbox_not_found", "Webhook does not reference a known Test order.", 404)
        token = principal.set(Principal(route["owner_uid"]))
        try:
            yield
        finally:
            principal.reset(token)

    def quota(self, key, limit, window=60):
        """Atomic cross-instance expensive-operation caps in authenticated Firestore."""
        if self.settings.storage_mode == "memory":
            return  # In-memory boundary counters cover unit tests.
        self.current()
        from google.cloud import firestore
        slot = int(time.time() // window)
        ref = self.client.collection("request_quotas").document(hashlib.sha256(key.encode()).hexdigest())
        @firestore.transactional
        def reserve(tx):
            doc = ref.get(transaction=tx, timeout=10)
            data = doc.to_dict() or {}
            count = data.get("count", 0) if data.get("window") == slot else 0
            if count >= limit:
                raise DomainError("rate_limit", "Processing quota reached. Try again later.", 429)
            tx.set(ref, {"count": count + 1, "window": slot, "window_seconds": window})
        try:
            # The emulator can deadlock concurrent pessimistic transactions on
            # the shared quota document until both bounded RPCs time out. Queue
            # this process's tiny reservations, while retaining the Firestore
            # transaction for cross-process atomicity and fail-closed limits.
            with self.lock:
                reserve(self.client.transaction(max_attempts=3))
        except DomainError:
            raise
        except Exception:
            raise DomainError("quota_unavailable", "Processing quota could not be checked. Try again later.", 503) from None
