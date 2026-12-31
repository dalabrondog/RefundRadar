from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from app.main import create_app
from app.core.config import Settings
from app.models.ledger import PaymentMethod, Scenario, CreateRefund, CreateTransaction
from app.services.errors import DomainError


@pytest.fixture
def app():
    return create_app(
        Settings(_env_file=None, storage_mode="memory", environment="test")
    )


@pytest.fixture
def client(app):
    with TestClient(app) as client:
        yield client


def operation(**kwargs):
    return {"operation_id": str(uuid4()), **kwargs}


def transaction_body(**kwargs):
    return operation(
        reference="TEST-" + uuid4().hex[:12],
        merchant="Synthetic shop",
        amount_paise=100001,
        method="UPI Merchant",
        scenario="successful_payment",
        date="2026-12-20",
        **kwargs,
    )


def make(client, **changes):
    body = transaction_body()
    body.update(changes)
    result = client.post("/api/v1/transactions", json=body)
    assert result.status_code == 201, result.text
    return result.json()


def refund(client, tx_id, amount):
    result = client.post(
        f"/api/v1/transactions/{tx_id}/refunds", json=operation(amount_paise=amount)
    )
    assert result.status_code == 201, result.text
    return result.json()


def move(client, refund_id, status):
    return client.post(
        f"/api/v1/refunds/{refund_id}/transitions", json=operation(status=status)
    )


@pytest.mark.parametrize("method", list(PaymentMethod))
@pytest.mark.parametrize("scenario", list(Scenario))
def test_every_instrument_and_scenario(client, method, scenario):
    tx = make(client, method=method, scenario=scenario)
    assert isinstance(tx["amount_paise"], int)
    assert tx["debited_paise"] == (
        0 if scenario == Scenario.FAILED_NO_DEBIT else 100001
    )
    assert tx["payment_status"] == (
        "failed"
        if scenario in {Scenario.FAILED_DEBIT, Scenario.FAILED_NO_DEBIT}
        else "succeeded"
    )
    expected = {
        Scenario.REFUND_PENDING: "pending",
        Scenario.REFUND_COMPLETED: "completed",
        Scenario.PARTIAL_REFUND: "completed",
    }
    if scenario in expected:
        assert tx["refunds"][0]["status"] == expected[scenario]
        assert tx["refunds"][0]["amount_paise"] == (
            50000 if scenario == Scenario.PARTIAL_REFUND else 100001
        )
    else:
        assert tx["refunds"] == []
    if scenario == Scenario.PARTIAL_REFUND:
        assert tx["refundable_paise"] == 50001
        assert tx["display_status"] == "Partial"
    assert client.get(f"/api/v1/transactions/{tx['id']}").json() == tx
    assert client.get(f"/api/v1/transactions/{tx['id']}/events").json() == tx["events"]


@pytest.mark.parametrize("amount", [0, -1, 1.5, "100", True, 1000000001])
def test_invalid_money(client, amount):
    body = transaction_body()
    body["amount_paise"] = amount
    response = client.post("/api/v1/transactions", json=body)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


@pytest.mark.parametrize(
    "changes",
    [
        {"date": "2026-12-21"},
        {"date": "2019-12-20"},
        {"method": "Wallet"},
        {"reference": "bad"},
        {"merchant": ""},
        {"scenario": "real_payment"},
        {"unexpected": True},
    ],
)
def test_input_validation(client, changes):
    body = transaction_body()
    body.update(changes)
    assert client.post("/api/v1/transactions", json=body).status_code == 422


def test_duplicate_reference_and_transaction_retry(client):
    body = transaction_body()
    first = client.post("/api/v1/transactions", json=body)
    assert client.post("/api/v1/transactions", json=body).json() == first.json()
    body["operation_id"] = str(uuid4())
    assert (
        client.post("/api/v1/transactions", json=body).json()["error"]["code"]
        == "duplicate_reference"
    )


def test_full_partial_and_failed_refund_reservations(client):
    tx = make(client, scenario="failed_with_debit")
    first = refund(client, tx["id"], 40000)
    second = refund(client, tx["id"], 60001)
    assert (
        client.get(f"/api/v1/transactions/{tx['id']}").json()["refundable_paise"] == 0
    )
    excessive = client.post(
        f"/api/v1/transactions/{tx['id']}/refunds", json=operation(amount_paise=1)
    )
    assert excessive.status_code == 409
    assert move(client, first["id"], "processing").status_code == 200
    assert move(client, first["id"], "completed").status_code == 200
    assert move(client, second["id"], "failed").status_code == 200
    view = client.get(f"/api/v1/transactions/{tx['id']}").json()
    assert view["recovered_paise"] == 40000
    assert view["refundable_paise"] == 60001
    replacement = refund(client, tx["id"], 60001)
    assert move(client, replacement["id"], "processing").status_code == 200
    assert move(client, replacement["id"], "completed").status_code == 200
    view = client.get(f"/api/v1/transactions/{tx['id']}").json()
    assert view["recovered_paise"] == 100001
    assert view["refundable_paise"] == 0
    assert view["payment_status"] == "failed"  # recovery never rewrites payment outcome
    assert view["display_status"] == "Recovered"


def test_invalid_transitions_and_no_debit(client):
    tx = make(client, scenario="failed_without_debit")
    assert (
        client.post(
            f"/api/v1/transactions/{tx['id']}/refunds", json=operation(amount_paise=1)
        ).status_code
        == 409
    )
    tx = make(client, scenario="refund_pending")
    identity = tx["refunds"][0]["id"]
    for target in ["pending", "completed"]:
        assert move(client, identity, target).status_code == 409
    assert move(client, identity, "processing").status_code == 200
    assert move(client, identity, "pending").status_code == 409
    assert move(client, identity, "failed").status_code == 200
    assert move(client, identity, "processing").status_code == 409


def test_completed_terminal_and_idempotent_transitions(client):
    tx = make(client, scenario="refund_pending")
    identity = tx["refunds"][0]["id"]
    body = operation(status="processing")
    first = client.post(f"/api/v1/refunds/{identity}/transitions", json=body)
    count = len(client.get(f"/api/v1/transactions/{tx['id']}/events").json())
    assert (
        client.post(f"/api/v1/refunds/{identity}/transitions", json=body).json()
        == first.json()
    )
    assert len(client.get(f"/api/v1/transactions/{tx['id']}/events").json()) == count
    changed = {**body, "status": "failed"}
    assert (
        client.post(f"/api/v1/refunds/{identity}/transitions", json=changed).json()[
            "error"
        ]["code"]
        == "operation_conflict"
    )
    assert move(client, identity, "completed").status_code == 200
    assert move(client, identity, "failed").status_code == 409


def test_refund_create_retry_does_not_reserve_twice(client):
    tx = make(client)
    body = operation(amount_paise=50000)
    url = f"/api/v1/transactions/{tx['id']}/refunds"
    first = client.post(url, json=body)
    assert client.post(url, json=body).json() == first.json()
    view = client.get(f"/api/v1/transactions/{tx['id']}").json()
    assert len(view["refunds"]) == 1 and view["refundable_paise"] == 50001


def test_filtering_sorting_pagination_and_export(client):
    response = client.get(
        "/api/v1/transactions",
        params={
            "status": "Pending",
            "method": "Credit card",
            "sort": "amount",
            "order": "asc",
            "page_size": 1,
        },
    )
    page = response.json()
    assert page["total"] == 2 and page["items"][0]["merchant"] == "Myntra"
    assert (
        client.get(
            "/api/v1/transactions",
            params={
                "status": "Pending",
                "method": "Credit card",
                "sort": "amount",
                "order": "asc",
                "page_size": 1,
                "page": 2,
            },
        ).json()["items"][0]["merchant"]
        == "Amazon India"
    )
    assert (
        client.get("/api/v1/transactions", params={"search": "102401"}).json()["total"]
        == 1
    )
    assert (
        client.get(
            "/api/v1/transactions",
            params={"date_from": "2026-12-19", "date_to": "2026-12-20"},
        ).json()["total"]
        == 2
    )
    assert (
        client.get("/api/v1/transactions", params={"attention": True}).json()["total"]
        == 3
    )
    assert (
        client.get("/api/v1/transactions", params={"search": "missing"}).json()["items"]
        == []
    )
    for params in [
        {"page": 0},
        {"page_size": 101},
        {"sort": "unknown"},
        {"date_from": "2026-12-20", "date_to": "2026-12-01"},
    ]:
        assert client.get("/api/v1/transactions", params=params).status_code == 422
    csv = client.get(
        "/api/v1/transactions/export.csv", params={"status": "Pending", "page_size": 1}
    ).text
    assert (
        len(csv.splitlines()) == 7
    )  # all six matching transactions, not just one page
    assert "8499.00" in csv


def test_dashboard_and_atomic_snapshot_consistency(client):
    snapshot = client.get("/api/v1/workspace").json()
    dashboard = snapshot["dashboard"]
    assert dashboard == client.get("/api/v1/dashboard").json()
    assert dashboard["pending_paise"] == 1665100
    assert dashboard["recovered_paise"] == 961800
    assert dashboard["open_disputes"] == 3
    assert dashboard["overdue_count"] == 2
    assert (
        sum(
            r["amount_paise"] for r in snapshot["refunds"] if r["status"] == "completed"
        )
        == dashboard["recovered_paise"]
    )
    assert (
        sum(t["pending_paise"] for t in snapshot["transactions"])
        == dashboard["pending_paise"]
    )
    tx = make(client, scenario="partial_refund")
    updated = client.get("/api/v1/dashboard").json()
    assert updated["recovered_paise"] == dashboard["recovered_paise"] + 50000
    assert (
        sum(b["recovered_paise"] for b in updated["refund_activity"])
        == updated["recovered_paise"]
    )
    assert updated["recent_transactions"][0]["id"] == tx["id"]
    assert updated["demo_date"] == "2026-12-20"


def test_dispute_validation_transitions_and_history(client):
    tx = make(client, scenario="failed_with_debit")
    body = operation(reason="Demo debit was not reversed")
    url = f"/api/v1/transactions/{tx['id']}/disputes"
    result = client.post(url, json=body)
    assert result.status_code == 201
    dispute = result.json()
    assert client.post(url, json=body).json() == dispute
    assert (
        client.post(url, json=operation(reason="Another active dispute")).status_code
        == 409
    )
    assert client.get(f"/api/v1/disputes/{dispute['id']}").json() == dispute
    for status in ["under_review", "resolved"]:
        assert (
            client.post(
                f"/api/v1/disputes/{dispute['id']}/transitions",
                json=operation(status=status),
            ).status_code
            == 200
        )
    assert (
        client.post(
            f"/api/v1/disputes/{dispute['id']}/transitions",
            json=operation(status="open"),
        ).status_code
        == 409
    )
    events = client.get(f"/api/v1/transactions/{tx['id']}/events").json()
    assert len({e["id"] for e in events}) == len(events) == 4
    assert [e["to_status"] for e in events] == [
        "failed",
        "open",
        "under_review",
        "resolved",
    ]
    no_debit = make(client, scenario="failed_without_debit")
    assert (
        client.post(
            f"/api/v1/transactions/{no_debit['id']}/disputes", json=body
        ).status_code
        == 409
    )


def test_reset_and_old_operation_retries(client):
    make(client)
    request = operation()
    first = client.post("/api/v1/demo/reset", json=request).json()
    assert first["dashboard"]["transaction_count"] == 12
    make(client)
    assert client.post("/api/v1/demo/reset", json=request).json() == first
    assert (
        client.get("/api/v1/workspace").json()["dashboard"]["transaction_count"] == 13
    )
    assert (
        client.post("/api/v1/demo/reset", json=operation()).json()["dashboard"][
            "transaction_count"
        ]
        == 12
    )


@pytest.mark.parametrize("resource", ["transactions", "refunds", "disputes"])
def test_missing_resources_and_consistent_errors(client, resource):
    response = client.get(f"/api/v1/{resource}/missing")
    assert response.status_code == 404
    assert set(response.json()["error"]) == {"code", "message", "details"}


def test_concurrent_reservation_and_same_operation_replay(app):
    service = app.state.ledger
    tx = service.create_transaction(CreateTransaction(**transaction_body()))

    def reserve(_):
        try:
            return service.create_refund(
                tx.id, CreateRefund(**operation(amount_paise=75000))
            )
        except DomainError as error:
            return error.code

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(reserve, range(8)))
    assert sum(not isinstance(result, str) for result in results) == 1
    assert service.transaction(tx.id).pending_paise == 75000
    request = CreateRefund(**operation(amount_paise=25001))
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(
            pool.map(lambda _: service.create_refund(tx.id, request), range(8))
        )
    assert len({r.id for r in results}) == 1
    assert service.transaction(tx.id).refundable_paise == 0
    assert len(service.transaction(tx.id).refunds) == 2
    # Concurrent completion attempts may process the same operation only once.
    from app.models.ledger import TransitionRefund

    identity = results[0].id
    service.transition_refund(
        identity, TransitionRefund(**operation(status="processing"))
    )
    request = TransitionRefund(**operation(status="completed"))
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(
            pool.map(lambda _: service.transition_refund(identity, request), range(8))
        )
    assert service.transaction(tx.id).recovered_paise == 25001
    assert (
        len(
            [
                e
                for e in service.transaction(tx.id).events
                if e.entity_id == identity and e.to_status == "completed"
            ]
        )
        == 1
    )


def test_failed_operation_rolls_back_and_cors_mutations(client):
    before = client.get("/api/v1/workspace").json()
    make_body = transaction_body()
    make_body.update(scenario="partial_refund", amount_paise=1)
    assert client.post("/api/v1/transactions", json=make_body).status_code == 422
    assert client.get("/api/v1/workspace").json() == before
    response = client.options(
        "/api/v1/transactions",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert response.status_code == 200
    assert "POST" in response.headers["access-control-allow-methods"]


@pytest.mark.parametrize("amount", [0, -1, True, 1.1, "10"])
def test_refund_amount_validation(client, amount):
    tx = make(client)
    response = client.post(
        f"/api/v1/transactions/{tx['id']}/refunds", json=operation(amount_paise=amount)
    )
    assert response.status_code == 422
    assert client.get(f"/api/v1/transactions/{tx['id']}").json()["refunds"] == []


def test_csv_formula_protection_and_openapi_contract(client):
    make(client, merchant='=HYPERLINK("synthetic")')
    exported = client.get("/api/v1/transactions/export.csv").text
    assert "'=HYPERLINK" in exported
    schema = client.get("/openapi.json").json()
    assert schema["paths"]["/api/v1/transactions"]["post"]["responses"]["201"]
    assert (
        schema["components"]["schemas"]["CreateTransaction"]["properties"][
            "amount_paise"
        ]["type"]
        == "integer"
    )
    assert client.get("/api/v1/refunds").json()
    assert client.get("/api/v1/disputes").json()


def test_repository_returned_records_are_isolated(app):
    service = app.state.ledger
    snapshot = service.snapshot()
    snapshot.transactions[0].merchant = "Modified outside repository"
    snapshot.transactions[0].refunds[0].amount_paise = 1
    assert service.transaction("demo-1").merchant == "IRCTC"
    assert service.transaction("demo-1").refunds[0].amount_paise == 245000
