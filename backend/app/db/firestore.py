"""Local-only Firestore adapter. One workspace guard serializes a small demo ledger."""

from contextlib import contextmanager
from copy import deepcopy
import os
from threading import RLock
from functools import wraps
from weakref import WeakValueDictionary
from google.auth.credentials import AnonymousCredentials
from google.cloud import firestore
from google.api_core.exceptions import GoogleAPICallError, RetryError, DeadlineExceeded
from app.core.config import Settings
from app.core.cloud_credentials import server_credentials
from app.db.repository import LedgerState
from app.models.ledger import (
    Transaction,
    Refund,
    Dispute,
    TransactionEvent,
    TransactionView,
    WorkspaceSnapshot,
)
from app.services.seed import seed_state
from app.services.errors import DomainError
from app.models.sandbox import SandboxOrder, GatewayOperation, WebhookReceipt

_client_lock = RLock()
_workspace_locks = WeakValueDictionary()
MODELS = {m.__name__: m for m in (TransactionView, Refund, Dispute, WorkspaceSnapshot)}
COLLECTIONS = {
    "transactions": Transaction,
    "refunds": Refund,
    "disputes": Dispute,
    "events": TransactionEvent,
    "sandbox_orders": SandboxOrder,
    "sandbox_operations": GatewayOperation,
    "sandbox_webhooks": WebhookReceipt,
}


class FirestoreLedgerRepository:
    def __init__(self, settings: Settings, *, owner_uid=None, client=None):
        # Revalidate even when called directly; never use ambient project/credentials.
        self.settings = Settings.model_validate(settings.model_dump())
        self.owner_uid = owner_uid
        if settings.storage_mode == "cloud" and not owner_uid:
            raise ValueError("Cloud repositories require explicit server-derived ownership.")
        self.rpc_timeout = 10 if settings.storage_mode == "cloud" else 2
        if self.settings.storage_mode not in {"firestore", "cloud"}:
            raise ValueError(
                "Firestore adapter requires explicit emulator configuration."
            )
        # SDK captures this standard emulator variable at construction. Restore ambient
        # state immediately; each constructed client retains its own local endpoint.
        with _client_lock:
            # The emulator can deadlock two local read-to-write transactions until
            # their RPC deadlines. One-worker local requests share a workspace lock;
            # the Firestore guard still provides cross-process atomicity.
            lock_key = (settings.firestore_emulator_host, settings.firestore_workspace)
            self._operation_lock = _workspace_locks.setdefault(lock_key, RLock())
            previous = os.environ.get("FIRESTORE_EMULATOR_HOST")
            if settings.storage_mode == "firestore":
                os.environ["FIRESTORE_EMULATOR_HOST"] = self.settings.firestore_emulator_host
            try:
                if client is not None:
                    self.client = client
                elif settings.storage_mode == "cloud":
                    credential = server_credentials(settings)
                    options = {"credentials": credential} if credential is not None else {}
                    self.client = firestore.Client(project=settings.firestore_project, **options)
                else:
                    self.client = firestore.Client(project="demo-refundradar", credentials=AnonymousCredentials())
            finally:
                if previous is None:
                    os.environ.pop("FIRESTORE_EMULATOR_HOST", None)
                else:
                    os.environ["FIRESTORE_EMULATOR_HOST"] = previous
        self.root = self.client.collection("workspaces").document(
            settings.firestore_workspace
        )
        # The high-level transaction helper does not expose per-RPC timeouts.
        # Bound its three control RPCs on this client, never process-wide.
        api = self.client._firestore_api
        if client is not None:
            return  # Shared client already has bounded transport methods.
        for name in ("begin_transaction", "commit", "rollback"):
            original = getattr(api, name)

            def bounded(method):
                @wraps(method)
                def invoke(*args, **kwargs):
                    return method(*args, **{**kwargs, "timeout": self.rpc_timeout, "retry": None})

                return invoke

            setattr(api, name, bounded(original))

    def _load(self, tx):
        meta = self.root.get(transaction=tx, retry=None, timeout=self.rpc_timeout)
        if not meta.exists:
            # Never silently re-seed orphaned data after a damaged/missing metadata doc.
            for name in (*COLLECTIONS, "operations"):
                if list(
                    self.root.collection(name)
                    .limit(1)
                    .stream(transaction=tx, retry=None, timeout=self.rpc_timeout)
                ):
                    raise DomainError(
                        "database_integrity",
                        "Local workspace metadata is missing. Restore a complete backup.",
                        503,
                    )
            return LedgerState() if self.owner_uid else seed_state(), LedgerState(), False
        values = meta.to_dict()
        if self.owner_uid and values.get("owner_uid") != self.owner_uid:
            raise DomainError("workspace_owner", "Workspace ownership could not be verified.", 403)
        if values.get("schema_version") != 1:
            raise DomainError(
                "database_schema",
                "Local database schema is unsupported. Restore a compatible backup.",
                503,
            )
        state = LedgerState(tick=values["tick"], revision=values["revision"])
        has_order = "order" in values
        seed = seed_state() if not has_order else None
        for name, model in COLLECTIONS.items():
            records = [
                model.model_validate(d.to_dict())
                for d in self.root.collection(name).stream(
                    transaction=tx, retry=None, timeout=self.rpc_timeout
                )
            ]
            by_id = {r.id: r for r in records}
            if has_order:
                order = values["order"].get(name, [])
                if len(order) != len(by_id) or set(order) != set(by_id):
                    raise DomainError(
                        "database_integrity",
                        "Local workspace document index is inconsistent. Restore a complete backup.",
                        503,
                    )
            else:
                # Add an order index to the initial development schema, without
                # replacing any stored entity. All new workspaces write it atomically.
                known = (
                    [e.id for e in seed.events]
                    if name == "events"
                    else list(getattr(seed, name))
                )
                order = [key for key in known if key in by_id] + sorted(
                    set(by_id) - set(known)
                )
            records = [by_id[key] for key in order]
            setattr(
                state,
                name,
                records if name == "events" else {r.id: r for r in records},
            )
        for doc in self.root.collection("operations").stream(
            transaction=tx, retry=None, timeout=self.rpc_timeout
        ):
            data = doc.to_dict()
            state.operations[doc.id] = (
                data["signature"],
                MODELS[data["result_type"]].model_validate(data["result"]),
            )
        return state, deepcopy(state), has_order

    def _write(self, tx, state, previous, existed):
        changes = []
        for name in COLLECTIONS:
            current = (
                {e.id: e for e in state.events}
                if name == "events"
                else getattr(state, name)
            )
            old = (
                {e.id: e for e in previous.events}
                if name == "events"
                else getattr(previous, name)
            )
            for identity in old.keys() - current.keys():
                changes.append((self.root.collection(name).document(identity), None))
            for identity, record in current.items():
                if identity not in old or record != old[identity]:
                    changes.append(
                        (
                            self.root.collection(name).document(identity),
                            record.model_dump(mode="json"),
                        )
                    )
        for identity, (signature, result) in state.operations.items():
            if identity not in previous.operations:
                if type(result).__name__ not in MODELS:
                    raise DomainError(
                        "database_receipt", "Unsupported operation receipt type.", 503
                    )
                changes.append(
                    (
                        self.root.collection("operations").document(identity),
                        {
                            "signature": signature,
                            "result_type": type(result).__name__,
                            "result": result.model_dump(mode="json"),
                        },
                    )
                )
        if not existed or state != previous:
            # Bound this aggregate design to a small prototype; reject rather than split
            # a financial operation into non-atomic writes.
            if len(changes) > 450:
                raise DomainError(
                    "workspace_capacity",
                    "Demo workspace is too large for an atomic update. Export a backup before maintenance.",
                    409,
                )
            tx.set(
                self.root,
                {
                    "schema_version": 1,
                    "tick": state.tick,
                    "revision": state.revision,
                    "synthetic_only": True,
                    **({"owner_uid": self.owner_uid} if self.owner_uid else {}),
                    "order": {
                        name: [e.id for e in state.events]
                        if name == "events"
                        else list(getattr(state, name))
                        for name in COLLECTIONS
                    },
                },
            )
            for ref, data in changes:
                tx.delete(ref) if data is None else tx.set(ref, data)

    def run(self, operation):
        with self._operation_lock:
            return self._run(operation)

    def _run(self, operation):
        @firestore.transactional
        def apply(tx):
            state, previous, existed = self._load(tx)
            result = operation(state)
            self._write(tx, state, previous, existed)
            return deepcopy(result)

        try:
            try:
                return apply(self.client.transaction(max_attempts=5))
            except DeadlineExceeded:
                # A commit deadline has an uncertain outcome. Re-read with a fresh
                # transaction: the same atomic operation receipt prevents duplicates.
                return apply(self.client.transaction(max_attempts=5))
        except (GoogleAPICallError, RetryError, ValueError) as error:
            raise DomainError(
                "database_unavailable",
                "Workspace storage is unavailable or busy. Retry the same operation later." if self.settings.storage_mode == "cloud" else "Local Firestore is unavailable or busy. Start the emulator and retry the same operation.",
                503,
            ) from error

    @contextmanager
    def unit_of_work(self):
        # Existing read API: materialize one consistent snapshot through the same
        # transaction callback; return detached state so callers cannot mutate storage.
        state = self.run(lambda state: deepcopy(state))
        before = deepcopy(state)
        yield state
        if state != before:
            raise RuntimeError(
                "Firestore unit_of_work is a detached read. Use run(callback) for atomic mutations."
            )

    def check(self):
        self.run(lambda state: None)
