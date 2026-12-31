import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from app.core.config import Settings
from app.db.repository import InMemoryLedgerRepository
from app.db.firestore import FirestoreLedgerRepository
from app.main import create_app
from app.models.ledger import (
    CreateTransaction,
    CreateRefund,
    TransitionRefund,
    CreateDispute,
    TransitionDispute,
    ResetDemo,
)
from app.services.ledger import LedgerService
from app.services.seed import seed_state
from app.services.errors import DomainError


def config(host="127.0.0.1:8080", workspace=None):
    return Settings(
        _env_file=None,
        storage_mode="firestore",
        firestore_emulator_host=host,
        firestore_workspace=workspace or "test-" + uuid4().hex,
    )


@pytest.fixture(params=["memory", "firestore"])
def repo(request):
    if request.param == "memory":
        yield InMemoryLedgerRepository(seed_state())
        return
    host = os.environ.get("REFUNDRADAR_TEST_EMULATOR")
    if not host:
        pytest.skip(
            "Set REFUNDRADAR_TEST_EMULATOR to explicitly run isolated emulator integration tests."
        )
    repository = FirestoreLedgerRepository(config(host))
    try:
        yield repository
    finally:
        assert repository.root.id.startswith("test-")
        repository.client.recursive_delete(repository.root)
        repository.client.close()


def create(service, **values):
    return service.create_transaction(
        CreateTransaction(
            operation_id=uuid4(),
            reference="TEST-" + uuid4().hex[:16],
            merchant="Synthetic contract shop",
            amount_paise=100000,
            method="UPI P2P",
            scenario="failed_with_debit",
            date="2026-12-18",
            **values,
        )
    )


def test_seed_is_idempotent_and_snapshots_detached(repo):
    service = LedgerService(repo)
    a = service.snapshot()
    assert len(a.transactions) == 12
    a.transactions.clear()
    assert len(service.snapshot().transactions) == 12
    if isinstance(repo, FirestoreLedgerRepository):
        other = LedgerService(FirestoreLedgerRepository(repo.settings))
        assert other.snapshot() == service.snapshot()


def test_atomic_rollback(repo):
    before = LedgerService(repo).snapshot()

    def fail(state):
        state.transactions.clear()
        state.revision += 1
        raise RuntimeError("rollback")

    with pytest.raises(RuntimeError):
        repo.run(fail)
    assert LedgerService(repo).snapshot() == before


def test_lifecycle_receipts_restart_and_dashboard(repo):
    service = LedgerService(repo)
    tx = create(service)
    request = CreateRefund(operation_id=uuid4(), amount_paise=100000)
    refund = service.create_refund(tx.id, request)
    duplicate = service.create_refund(tx.id, request)
    assert duplicate == refund
    service.transition_refund(
        refund.id, TransitionRefund(operation_id=uuid4(), status="processing")
    )
    service.transition_refund(
        refund.id, TransitionRefund(operation_id=uuid4(), status="completed")
    )
    if isinstance(repo, FirestoreLedgerRepository):
        service = LedgerService(FirestoreLedgerRepository(repo.settings))
    assert service.create_refund(tx.id, request) == refund
    result = service.transaction(tx.id)
    assert result.recovered_paise == 100000 and result.refundable_paise == 0
    assert len([e for e in result.events if e.entity_type == "refund"]) == 3
    assert service.snapshot().dashboard.recovered_paise == 961800 + 100000
    with pytest.raises(DomainError):
        service.transition_refund(
            refund.id, TransitionRefund(operation_id=uuid4(), status="processing")
        )


def test_dispute_filter_sort_pagination_reset_receipts(repo):
    service = LedgerService(repo)
    tx = create(service)
    dispute = service.create_dispute(
        tx.id,
        CreateDispute(operation_id=uuid4(), reason="Synthetic debit not reversed"),
    )
    service.transition_dispute(
        dispute.id, TransitionDispute(operation_id=uuid4(), status="under_review")
    )
    assert service.transaction(tx.id).disputes[0].status == "under_review"
    page = service.list_transactions(
        search=tx.reference, sort="amount", order="asc", page_size=1
    )
    assert page.total == 1 and page.items[0].id == tx.id
    assert len(service.list_transactions(page=2, page_size=8).items) == 5
    reset = ResetDemo(operation_id=uuid4())
    receipt = service.reset(reset)
    assert len(receipt.transactions) == 12
    create(service)
    assert service.reset(reset) == receipt
    assert len(service.snapshot().transactions) == 13


def test_concurrent_refunds_and_reference_uniqueness(repo):
    service = LedgerService(repo)
    tx = create(service)
    services = (
        [service, LedgerService(FirestoreLedgerRepository(repo.settings))]
        if isinstance(repo, FirestoreLedgerRepository)
        else [service, service]
    )

    def reserve(i):
        try:
            return services[i].create_refund(
                tx.id, CreateRefund(operation_id=uuid4(), amount_paise=75000)
            )
        except DomainError as error:
            return error

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(reserve, (0, 1)))
    assert sum(not isinstance(r, DomainError) for r in results) == 1
    assert service.transaction(tx.id).pending_paise == 75000
    with pytest.raises(DomainError):
        service.create_transaction(
            CreateTransaction(
                operation_id=uuid4(),
                reference=tx.reference,
                merchant="Duplicate synthetic",
                amount_paise=100,
                method="UPI P2P",
                scenario="successful_payment",
                date="2026-12-18",
            )
        )


@pytest.mark.parametrize(
    "host",
    [
        None,
        "firestore.googleapis.com:443",
        "https://127.0.0.1:8080",
        "0.0.0.0:8080",
        "localhost:99999",
    ],
)
def test_production_and_missing_hosts_rejected(host):
    with pytest.raises(ValueError):
        config(host)


def test_database_unavailable_is_503_not_memory_fallback():
    settings = config("127.0.0.1:1")
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/v1/health").status_code == 200
        response = client.get("/api/v1/workspace")
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "database_unavailable"
        assert client.get("/api/v1/storage").json()["available"] is False


def test_concurrent_identical_receipts_and_conflicting_reuse(repo):
    service = LedgerService(repo)
    tx = create(service)
    request = CreateRefund(operation_id=uuid4(), amount_paise=50000)
    other = (
        LedgerService(FirestoreLedgerRepository(repo.settings))
        if isinstance(repo, FirestoreLedgerRepository)
        else service
    )
    with ThreadPoolExecutor(2) as pool:
        a = pool.submit(service.create_refund, tx.id, request)
        b = pool.submit(other.create_refund, tx.id, request)
        assert a.result() == b.result()
    view = service.transaction(tx.id)
    assert len(view.refunds) == 1 and view.pending_paise == 50000
    assert len([e for e in view.events if e.entity_type == "refund"]) == 1
    with pytest.raises(DomainError, match="Operation ID"):
        other.create_refund(tx.id, request.model_copy(update={"amount_paise": 25000}))


def test_regulatory_results_survive_storage_and_resolution(repo):
    from datetime import date
    from app.services.regulatory import RegulatoryService

    service = LedgerService(repo)
    tx = create(
        service,
        failure_context={
            "failure_scenario": "beneficiary_not_credited",
            "domestic": True,
            "customer_fault": False,
        },
    )
    assessment = RegulatoryService(service).evaluate_transaction(tx.id)
    assert assessment.reversal_deadline == date(2026, 12, 19)
    assert assessment.estimated_compensation_paise == 10000
    refund = service.create_refund(
        tx.id, CreateRefund(operation_id=uuid4(), amount_paise=100000)
    )
    for status in ("processing", "completed"):
        service.transition_refund(
            refund.id, TransitionRefund(operation_id=uuid4(), status=status)
        )
    if isinstance(repo, FirestoreLedgerRepository):
        service = LedgerService(FirestoreLedgerRepository(repo.settings))
    final = RegulatoryService(service).evaluate_transaction(tx.id, date(2026, 12, 21))
    assert final.accrual_stopped and final.final_estimated_compensation_paise == 10000
