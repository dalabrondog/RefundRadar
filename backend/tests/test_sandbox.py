from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import hashlib
import hmac
import json
import os
from uuid import uuid4
from unittest.mock import Mock
import pytest
from pydantic import SecretStr, ValidationError
from fastapi.testclient import TestClient
from app.core.config import Settings
from app.db.repository import InMemoryLedgerRepository
from app.services.seed import seed_state
from app.services.ledger import LedgerService
from app.models.sandbox import CreateSandboxOrder, CreateSandboxRefund, CheckoutVerification
from app.services.payments.sandbox import SandboxService
from app.services.payments.razorpay import RazorpayTestProvider, ProviderFailure
from app.services.errors import DomainError
from app.main import create_app
from fake_razorpay import FakeRazorpay

WEBHOOK = "synthetic-local-webhook-secret-for-tests"
API_SECRET = "synthetic-api-secret-test-only"


def config(**values):
    return Settings(_env_file=None, storage_mode="memory", razorpay_enabled=True, razorpay_test_key_id="rzp_test_Dummy00001", razorpay_test_key_secret=SecretStr(API_SECRET), razorpay_webhook_secret=SecretStr(WEBHOOK), **values)


@pytest.fixture(params=["memory", "firestore"])
def service(request):
    settings = config()
    if request.param == "firestore":
        host = os.environ.get("REFUNDRADAR_TEST_EMULATOR")
        if not host:
            pytest.skip("Explicit emulator opt-in required")
        from app.db.firestore import FirestoreLedgerRepository
        settings = Settings.model_validate({**settings.model_dump(), "storage_mode": "firestore", "firestore_emulator_host": host, "firestore_workspace": "test-sandbox-" + uuid4().hex})
        repository = FirestoreLedgerRepository(settings)
    else:
        repository = InMemoryLedgerRepository(seed_state())
    service = SandboxService(settings, repository, FakeRazorpay())
    try:
        yield service
    finally:
        if request.param == "firestore":
            repository.client.recursive_delete(repository.root)
            repository.client.close()


def create(service, amount=100000):
    return service.create(CreateSandboxOrder(operation_id=uuid4(), amount_paise=amount))


def paid(service, status="captured"):
    order = create(service)
    payment = service.provider.pay(order.provider_order_id, status)
    return service.reconcile(order.id), payment["id"]


def refund(service, order, payment, amount):
    return service.refund(order.id, CreateSandboxRefund(operation_id=uuid4(), payment_id=payment, amount_paise=amount))


def signed(order, payment_id, event="payment.captured"):
    raw = json.dumps({"event": event, "payload": {"payment": {"entity": {"id": payment_id, "order_id": order.provider_order_id}}}}, separators=(",", ":")).encode()
    return raw, hmac.new(WEBHOOK.encode(), raw, hashlib.sha256).hexdigest()


def test_config_rejects_live_keys_and_missing_enabled_secrets():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, storage_mode="memory", razorpay_test_key_id="rzp_live_Forbidden001")
    with pytest.raises(ValidationError):
        Settings(_env_file=None, storage_mode="memory", razorpay_enabled=True)
    settings = Settings(_env_file=None, storage_mode="memory")
    provider = RazorpayTestProvider(settings)
    with pytest.raises(ProviderFailure):
        provider.call("POST", "orders", {})
    settings.razorpay_test_key_id = "rzp_live_Forbidden001"
    settings.razorpay_enabled = True
    with pytest.raises(ProviderFailure):
        provider.call("POST", "orders", {})


def test_invalid_configuration_does_not_print_private_environment():
    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None, storage_mode="memory", razorpay_test_key_id="rzp_live_Forbidden001", razorpay_test_key_secret=API_SECRET, gemini_api_key="synthetic-other-api-secret")
    assert API_SECRET not in str(error.value)
    assert "synthetic-other-api-secret" not in str(error.value)


@pytest.mark.parametrize("amount", [True, 1.2, "100", 0, -1, 1000001])
def test_strict_paise_limits(amount):
    with pytest.raises(ValidationError):
        CreateSandboxOrder(operation_id=uuid4(), amount_paise=amount)


def test_order_idempotency_and_internal_simulator_unchanged(service):
    before = LedgerService(service.repository).snapshot()
    request = CreateSandboxOrder(operation_id=uuid4(), amount_paise=100000)
    a, b = service.create(request), service.create(request)
    assert a == b and a.sync == "synchronized" and a.evidence == "mocked_test_provider"
    assert sum(method == "POST" for method, *_ in service.provider.calls) == 1
    assert LedgerService(service.repository).snapshot() == before
    with pytest.raises(DomainError):
        service.create(request.model_copy(update={"amount_paise": 200000}))


def test_checkout_signature_requires_server_stored_order_and_captured_fetch(service):
    order = create(service)
    checkout = service.checkout(order.id)
    assert checkout.key_id.startswith("rzp_test_") and checkout.test_mode
    payment = service.provider.pay(order.provider_order_id)
    signature = hmac.new(API_SECRET.encode(), f'{order.provider_order_id}|{payment["id"]}'.encode(), hashlib.sha256).hexdigest()
    payload = CheckoutVerification(razorpay_order_id=order.provider_order_id, razorpay_payment_id=payment["id"], razorpay_signature=signature)
    with pytest.raises(DomainError):
        service.verify(order.id, payload.model_copy(update={"razorpay_signature": "0" * 64}))
    with pytest.raises(DomainError):
        service.verify(order.id, payload.model_copy(update={"razorpay_order_id": "order_Other"}))
    verified = service.verify(order.id, payload)
    assert verified.payments[payment["id"]].status == "captured"
    assert any(path == "payments/" + payment["id"] for _, path, *_ in service.provider.calls)


def test_failed_and_authorized_are_not_successful_refundable_payments(service):
    for status in ["failed", "authorized"]:
        order, pid = paid(service, status)
        assert order.payments[pid].status == status
        assert service.present(order).balances[pid].refundable_paise == 0
        with pytest.raises(DomainError):
            refund(service, order, pid, 100)


def test_partial_full_refunds_and_duplicate_prevention(service):
    order, pid = paid(service)
    request = CreateSandboxRefund(operation_id=uuid4(), payment_id=pid, amount_paise=25000)
    first = service.refund(order.id, request)
    assert service.refund(order.id, request) == first
    assert len(first.refunds) == 1
    assert service.present(first).balances[pid].refundable_paise == 75000
    full = refund(service, order, pid, 75000)
    assert service.present(full).balances[pid].refundable_paise == 0
    with pytest.raises(DomainError):
        refund(service, order, pid, 1)
    assert all(r.status == "processed" for r in full.refunds.values())
    posts = [call for call in service.provider.calls if call[0] == "POST" and call[1].endswith("/refund")]
    assert len(posts) == 2 and posts[0][3]["X-Refund-Idempotency"].startswith("rr_")


def test_pending_reservation_prevents_excess_and_provider_status_reconciles(service):
    order, pid = paid(service)
    service.provider.pending_refunds = True
    pending = refund(service, order, pid, 70000)
    assert service.present(pending).balances[pid].reserved_paise == 70000
    with pytest.raises(DomainError):
        refund(service, order, pid, 40000)
    entity = next(iter(service.provider.refunds.values()))
    entity["status"] = "processed"
    service.provider.payments[pid]["amount_refunded"] = 70000
    updated = service.reconcile(order.id)
    assert service.present(updated).balances[pid].refundable_paise == 30000


def test_uncertain_order_recovers_by_receipt_without_second_post(service):
    service.provider.timeout_after_accept = True
    request = CreateSandboxOrder(operation_id=uuid4(), amount_paise=100000)
    uncertain = service.create(request)
    assert uncertain.sync == "uncertain" and uncertain.provider_order_id is None
    assert service.create(request).id == uncertain.id
    recovered = service.reconcile(uncertain.id)
    assert recovered.provider_order_id and recovered.sync == "synchronized"
    assert sum(method == "POST" for method, *_ in service.provider.calls) == 1


def test_uncertain_refund_keeps_reservation_and_recovers_without_resubmit(service):
    order, pid = paid(service)
    service.provider.timeout_after_accept = True
    request = CreateSandboxRefund(operation_id=uuid4(), payment_id=pid, amount_paise=40000)
    uncertain = service.refund(order.id, request)
    assert uncertain.sync == "uncertain" and uncertain.refunds[str(request.operation_id)].status == "uncertain"
    assert service.refund(order.id, request).id == order.id
    recovered = service.reconcile(order.id)
    assert recovered.sync == "synchronized"
    assert recovered.refunds[str(request.operation_id)].status == "processed"
    assert service.present(recovered).balances[pid].refundable_paise == 60000
    assert sum(method == "POST" and path.endswith("/refund") for method, path, *_ in service.provider.calls) == 1


def test_concurrent_duplicate_and_excessive_refunds(service):
    order, pid = paid(service)
    request = CreateSandboxRefund(operation_id=uuid4(), payment_id=pid, amount_paise=75000)
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: service.refund(order.id, request), range(2)))
    assert all(r.id == order.id for r in results)
    assert sum(method == "POST" and path.endswith("/refund") for method, path, *_ in service.provider.calls) == 1
    with pytest.raises(DomainError):
        refund(service, order, pid, 30000)


def test_webhook_signature_duplicate_conflict_and_out_of_order(service):
    order, pid = paid(service)
    raw, signature = signed(order, pid)
    with pytest.raises(DomainError):
        service.webhook(raw + b" ", signature, "event-1", True)
    first = service.webhook(raw, signature, "event-1", True)
    assert first.events[-1].origin == "local_signed_replay"
    call_count = len(service.provider.calls)
    assert service.webhook(raw, signature, "event-1", True) == first
    assert len(service.provider.calls) == call_count
    altered, altered_signature = signed(order, pid, "payment.authorized")
    with pytest.raises(DomainError):
        service.webhook(altered, altered_signature, "event-1", True)
    service.provider.stale = True
    late = service.webhook(altered, altered_signature, "event-2", True)
    assert late.payments[pid].status == "captured"
    assert len(service.repository.run(lambda s: s.sandbox_webhooks)) == 2


def test_missing_refund_after_timeout_stays_reserved(service):
    order, pid = paid(service)
    original = service.provider.call
    def timeout(method, path, *args, **kwargs):
        if method == "POST" and path.endswith("/refund"):
            raise ProviderFailure("Synthetic unknown dispatch", True)
        return original(method, path, *args, **kwargs)
    service.provider.call = timeout
    result = refund(service, order, pid, 50000)
    result = service.reconcile(order.id)
    assert result.sync == "uncertain"
    assert service.present(result).balances[pid].reserved_paise == 50000
    with pytest.raises(DomainError):
        refund(service, order, pid, 100)


def test_refund_webhook_early_delivery_duplicate_and_old_event(service):
    order, pid = paid(service)
    service.provider.pending_refunds = True
    result = refund(service, order, pid, 25000)
    rid = next(iter(result.refunds.values())).provider_id
    # Event claims completion before the API agrees: retain pending reservation.
    raw = json.dumps({"event": "refund.processed", "payload": {"refund": {"entity": {"id": rid, "payment_id": pid}}}}).encode()
    signature = hmac.new(WEBHOOK.encode(), raw, hashlib.sha256).hexdigest()
    early = service.webhook(raw, signature, "early-refund", True)
    assert next(iter(early.refunds.values())).status == "pending"
    assert service.present(early).balances[pid].reserved_paise == 25000
    service.provider.refunds[rid]["status"] = "processed"
    service.provider.payments[pid]["amount_refunded"] = 25000
    complete = service.webhook(raw, signature, "completed-refund", True)
    assert next(iter(complete.refunds.values())).status == "processed"
    calls = len(service.provider.calls)
    assert service.webhook(raw, signature, "completed-refund", True) == complete
    assert len(service.provider.calls) == calls
    service.provider.refunds[rid]["status"] = "pending"
    old = service.webhook(raw, signature, "late-refund", True)
    assert next(iter(old.refunds.values())).status == "processed"


def test_definite_refund_rejection_releases_reservation(service):
    order, pid = paid(service)
    original = service.provider.call
    def reject(method, path, *args, **kwargs):
        if method == "POST":
            raise ProviderFailure("Synthetic definite rejection", False)
        return original(method, path, *args, **kwargs)
    service.provider.call = reject
    result = refund(service, order, pid, 25000)
    assert next(iter(result.refunds.values())).status == "failed"
    assert service.present(result).balances[pid].reserved_paise == 0
    assert service.present(result).balances[pid].refundable_paise == 100000


def test_webhook_completion_during_post_cannot_regress_refund(service):
    order, pid = paid(service)
    original = service.provider.call
    def complete_before_response(method, path, *args, **kwargs):
        result = original(method, path, *args, **kwargs)
        if method == "POST" and path.endswith("/refund"):
            service.reconcile(order.id)
            # POST response is older than the already observed provider state.
            result["status"] = "pending"
        return result
    service.provider.call = complete_before_response
    result = refund(service, order, pid, 25000)
    assert next(iter(result.refunds.values())).status == "processed"
    assert service.present(result).balances[pid].reserved_paise == 0


def test_provider_pending_aggregate_is_counted_once_and_failure_releases_it(service):
    order, pid = paid(service)
    service.provider.pending_refunds = True
    result = refund(service, order, pid, 30000)
    row = next(iter(result.refunds.values()))
    service.provider.payments[pid]["amount_refunded"] = 30000
    result = service.reconcile(order.id)
    balance = service.present(result).balances[pid]
    assert (balance.refunded_paise, balance.reserved_paise, balance.refundable_paise) == (0, 30000, 70000)
    remaining = refund(service, order, pid, 70000)
    assert len(remaining.refunds) == 2
    service.provider.refunds[row.provider_id]["status"] = "failed"
    service.provider.payments[pid]["amount_refunded"] = 0
    released = service.reconcile(order.id)
    balance = service.present(released).balances[pid]
    assert balance.refunded_paise == 0 and balance.refundable_paise == 30000


def test_provider_conflict_is_uncertain_and_errors_are_sanitized(monkeypatch):
    session = Mock()
    session.__enter__ = Mock(return_value=session)
    session.__exit__ = Mock(return_value=False)
    session.request.return_value.status_code = 409
    monkeypatch.setattr("app.services.payments.razorpay.requests.Session", lambda: session)
    with pytest.raises(ProviderFailure) as raised:
        RazorpayTestProvider(config()).call("POST", "orders", {})
    assert raised.value.uncertain
    assert API_SECRET not in raised.value.message
    assert session.request.call_count == 1


def test_api_contract_secrets_and_webhook_body_limit(service):
    client = TestClient(create_app(service.settings, service.repository, payment_provider=service.provider))
    before = client.get("/api/v1/workspace").json()
    result = client.post("/api/v1/sandbox/orders", json={"operation_id": str(uuid4()), "amount_paise": 100000})
    assert result.status_code == 200
    assert API_SECRET not in result.text and WEBHOOK not in result.text
    assert result.json()["source"] == "razorpay_sandbox"
    assert client.get("/api/v1/workspace").json() == before
    assert client.post("/api/v1/sandbox/webhooks/replay", content=b"x" * 262145).status_code == 413
    assert client.post("/api/v1/sandbox/webhooks/replay", content=b"{}", headers={"x-razorpay-event-id": "event-1", "x-razorpay-signature": "bad"}).status_code == 400


def test_firestore_restart_preserves_provider_intents_and_receipts(service):
    if service.settings.storage_mode != "firestore":
        return
    from app.db.firestore import FirestoreLedgerRepository
    order, pid = paid(service)
    result = refund(service, order, pid, 20000)
    raw, signature = signed(result, pid)
    result = service.webhook(raw, signature, "durable-event", True)
    other_repo = FirestoreLedgerRepository(service.settings)
    try:
        other = SandboxService(service.settings, other_repo, service.provider)
        assert other.get(order.id) == result
        count = len(service.provider.calls)
        assert other.webhook(raw, signature, "durable-event", True) == result
        assert len(service.provider.calls) == count
    finally:
        other_repo.client.close()
