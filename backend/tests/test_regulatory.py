from copy import deepcopy
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from app.main import create_app
from app.core.config import Settings
from app.services.regulatory import load_catalog, RuleCatalog


@pytest.fixture
def client():
    with TestClient(
        create_app(Settings(_env_file=None, storage_mode="memory", environment="test"))
    ) as client:
        yield client


def facts(**changes):
    return {
        "failure_scenario": "beneficiary_not_credited",
        "domestic": True,
        "customer_fault": False,
        **changes,
    }


def example(**changes):
    return {
        "payment_method": "UPI P2P",
        "payment_status": "failed",
        "amount_paise": 100000,
        "debited_paise": 100000,
        "transaction_date": "2026-12-17",
        "as_of": "2026-12-20",
        "facts": facts(),
        "resolution_status": "unresolved",
        **changes,
    }


def evaluate(client, **changes):
    response = client.post("/api/v1/regulatory/compensation", json=example(**changes))
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.parametrize(
    "day,source",
    [("2026-12-17", "rbi-tat-2019"), ("2026-12-24", "rbi-customer-protection-2026")],
)
@pytest.mark.parametrize(
    "method,failure,days",
    [
        ("UPI P2P", "beneficiary_not_credited", 1),
        ("UPI Merchant", "merchant_confirmation_missing", 5),
        ("ATM", "cash_not_dispensed", 5),
        ("Card transfer", "beneficiary_not_credited", 1),
        ("Debit card", "merchant_confirmation_missing", 5),
        ("Credit card", "merchant_confirmation_missing", 5),
    ],
)
def test_supported_method_and_version(client, day, source, method, failure, days):
    result = evaluate(
        client,
        payment_method=method,
        transaction_date=day,
        as_of="2026-12-26",
        facts=facts(failure_scenario=failure),
    )
    assert result["eligibility"] == "supported"
    assert result["source"]["id"] == source
    assert result["rule"]["deadline_calendar_days"] == days
    assert result["rule"]["compensation_rate_paise_per_day"] == 10000
    assert result["principal_paise"] == 100000


@pytest.mark.parametrize(
    "as_of,expected",
    [("2026-12-17", 0), ("2026-12-18", 0), ("2026-12-19", 1), ("2026-12-20", 2)],
)
def test_before_on_after_deadline(client, as_of, expected):
    result = evaluate(client, as_of=as_of)
    assert result["reversal_deadline"] == "2026-12-18"
    assert result["overdue_calendar_days"] == expected
    assert result["estimated_compensation_paise"] == expected * 10000
    assert result["final_estimated_compensation_paise"] is None


@pytest.mark.parametrize(
    "resolved,days",
    [
        ("2026-12-17T18:00:00+05:30", 0),
        ("2026-12-18T23:59:00+05:30", 0),
        ("2026-12-19T00:00:00+05:30", 1),
        ("2026-12-19T23:40:00Z", 2),
    ],
)
def test_resolved_compensation_stops(client, resolved, days):
    result = evaluate(
        client,
        resolution_status="full_reversal",
        resolved_at=resolved,
        as_of="2026-12-26",
    )
    assert result["accrual_stopped"] is True
    assert result["estimated_compensation_paise"] == days * 10000
    assert result["final_estimated_compensation_paise"] == days * 10000


@pytest.mark.parametrize(
    "changes,status",
    [
        ({"payment_status": "succeeded"}, "ineligible"),
        ({"debited_paise": 0}, "ineligible"),
        ({"facts": facts(failure_scenario="ordinary_merchant_refund")}, "ineligible"),
        ({"facts": facts(domestic=False)}, "ineligible"),
        ({"facts": facts(customer_fault=True)}, "ineligible"),
        ({"facts": facts(domestic=None)}, "manual_review"),
        ({"facts": facts(customer_fault=None)}, "manual_review"),
        ({"facts": facts(failure_scenario="unknown")}, "manual_review"),
        ({"payment_status": "unknown"}, "manual_review"),
        ({"payment_method": "NEFT"}, "unsupported"),
        ({"facts": facts(failure_scenario="cash_not_dispensed")}, "unsupported"),
        ({"transaction_date": "2019-10-14"}, "unsupported"),
        ({"resolution_status": "partial"}, "manual_review"),
        ({"resolution_status": "unknown"}, "manual_review"),
        ({"debited_paise": 50000}, "manual_review"),
        ({"as_of": "2027-01-01"}, "manual_review"),
        ({"transaction_date": "9999-12-25", "as_of": "9999-12-26"}, "manual_review"),
    ],
)
def test_no_fabricated_entitlement(client, changes, status):
    result = evaluate(client, **changes)
    assert result["eligibility"] == status
    assert result["estimated_compensation_paise"] is None
    assert result["final_estimated_compensation_paise"] is None


@pytest.mark.parametrize(
    "changes",
    [
        {"amount_paise": 0},
        {"amount_paise": 1.5},
        {"amount_paise": True},
        {"amount_paise": "100"},
        {"debited_paise": 100001},
        {"as_of": "2026-12-16"},
        {"resolution_status": "full_reversal"},
        {"resolved_at": "2026-12-19T00:00:00Z"},
        {"resolution_status": "full_reversal", "resolved_at": "2026-12-16T10:00:00Z"},
        {"resolution_status": "full_reversal", "resolved_at": "2026-12-21T10:00:00Z"},
        {"resolution_status": "full_reversal", "resolved_at": "2026-12-19T10:00:00"},
        {"facts": facts(domestic="yes")},
        {"facts": facts(failure_scenario="invented_rule")},
        {"transaction_date": None},
        {"transaction_at": "2026-12-17T10:00:00Z"},
    ],
)
def test_invalid_input(client, changes):
    response = client.post("/api/v1/regulatory/evaluate", json=example(**changes))
    assert response.status_code == 422
    assert response.json()["error"]["code"] in {
        "validation_error",
        "invalid_regulatory_dates",
    }


@pytest.mark.parametrize(
    "stamp,day,deadline",
    [
        ("2026-12-17T23:45:00Z", "2026-12-18", "2026-12-19"),
        ("2026-12-17T23:59:00-10:00", "2026-12-18", "2026-12-19"),
        ("2026-12-17T00:00:00+05:30", "2026-12-17", "2026-12-18"),
    ],
)
def test_timezone_boundaries(client, stamp, day, deadline):
    result = evaluate(client, transaction_date=None, transaction_at=stamp)
    assert result["transaction_date"] == day and result["reversal_deadline"] == deadline


def test_intra_day_reversal_cannot_predate_transaction(client):
    response = client.post(
        "/api/v1/regulatory/evaluate",
        json=example(
            transaction_date=None,
            transaction_at="2026-12-17T15:00:00Z",
            resolution_status="full_reversal",
            resolved_at="2026-12-17T14:00:00Z",
        ),
    )
    assert response.status_code == 422


@pytest.mark.parametrize(
    "day,as_of,expected",
    [
        ("2024-02-28", "2024-03-01", "2024-02-29"),
        ("2026-12-18", "2026-12-20", "2026-12-19"),
        ("2025-12-31", "2026-01-03", "2026-01-01"),
        ("2019-10-15", "2019-10-18", "2019-10-16"),
    ],
)
def test_calendar_days_include_leap_weekend_year(client, day, as_of, expected):
    result = evaluate(client, transaction_date=day, as_of=as_of)
    assert result["reversal_deadline"] == expected


def transaction(client, **changes):
    response = client.post(
        "/api/v1/transactions",
        json={
            "operation_id": str(uuid4()),
            "reference": "RULE-" + uuid4().hex[:10],
            "merchant": "Synthetic failure",
            "amount_paise": 100000,
            "method": "UPI P2P",
            "scenario": "failed_with_debit",
            "date": "2026-12-18",
            "failure_context": facts(),
            **changes,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_integrated_full_reversal_and_deterministic_complaint(client):
    tx = transaction(client)
    url = f"/api/v1/regulatory/transactions/{tx['id']}"
    result = client.get(url + "/evaluation").json()
    assert (
        result["overdue_calendar_days"] == 1
        and result["estimated_compensation_paise"] == 10000
    )
    draft = client.post(url + "/complaint-draft", json={}).json()
    assert draft == client.post(url + "/complaint-draft", json={}).json()
    assert draft["sent"] is False
    assert tx["reference"] in draft["text"] and "RBI/2019-20/67" in draft["text"]
    assert "not a guaranteed payment" in draft["text"]
    refund = client.post(
        f"/api/v1/transactions/{tx['id']}/refunds",
        json={"operation_id": str(uuid4()), "amount_paise": 100000},
    ).json()
    for status in ["processing", "completed"]:
        assert (
            client.post(
                f"/api/v1/refunds/{refund['id']}/transitions",
                json={"operation_id": str(uuid4()), "status": status},
            ).status_code
            == 200
        )
    for as_of in ["2026-12-20", "2026-12-21", "2026-12-26"]:
        completed = client.get(url + "/evaluation", params={"as_of": as_of}).json()
        assert (
            completed["accrual_stopped"]
            and completed["final_estimated_compensation_paise"] == 10000
        )
    view = client.get(f"/api/v1/transactions/{tx['id']}").json()
    assert view["recovered_paise"] == 100000 and view["payment_status"] == "failed"
    assert view["failure_context"] == facts()


def test_partial_refund_withholds_estimate_even_after_two_parts(client):
    tx = transaction(client)
    for amount in [40000, 60000]:
        refund = client.post(
            f"/api/v1/transactions/{tx['id']}/refunds",
            json={"operation_id": str(uuid4()), "amount_paise": amount},
        ).json()
        for status in ["processing", "completed"]:
            client.post(
                f"/api/v1/refunds/{refund['id']}/transitions",
                json={"operation_id": str(uuid4()), "status": status},
            )
        result = client.get(
            f"/api/v1/regulatory/transactions/{tx['id']}/evaluation"
        ).json()
        assert (
            result["eligibility"] == "manual_review"
            and result["estimated_compensation_paise"] is None
        )


def test_existing_unknown_success_and_ordinary_refund_not_qualified(client):
    assert (
        client.get("/api/v1/regulatory/transactions/demo-5/evaluation").json()[
            "eligibility"
        ]
        == "manual_review"
    )
    for identity in ["demo-1", "demo-7", "demo-10"]:
        result = client.get(
            f"/api/v1/regulatory/transactions/{identity}/evaluation"
        ).json()
        assert (
            result["eligibility"] == "ineligible"
            and result["estimated_compensation_paise"] is None
        )
    draft = client.post(
        "/api/v1/regulatory/transactions/demo-10/complaint-draft", json={}
    ).json()
    assert "No specific compensation entitlement is asserted" in draft["text"]


def test_rules_sources_and_errors(client):
    rules = client.get("/api/v1/regulatory/rules").json()
    assert len(rules) == 10
    sources = client.get("/api/v1/regulatory/sources").json()
    assert len(sources) == 3
    for source in sources:
        assert source == client.get("/api/v1/regulatory/sources/" + source["id"]).json()
    for url in [
        "/api/v1/regulatory/sources/missing",
        "/api/v1/regulatory/transactions/missing/evaluation",
    ]:
        response = client.get(url)
        assert response.status_code == 404 and "error" in response.json()
    assert client.get("/openapi.json").json()["paths"][
        "/api/v1/regulatory/compensation"
    ]["post"]


def escalation(**changes):
    return {
        "as_of": "2026-12-20",
        "complaint_received_on": "2026-11-01",
        "written_complaint_and_proof": True,
        "entity_covered": True,
        "response_period_checked": True,
        "applicable_response_days": 30,
        "parallel_adjudication": False,
        "other_maintainability_confirmed": True,
        **changes,
    }


@pytest.mark.parametrize(
    "changes,status",
    [
        ({}, "timing_window_open_manual_review"),
        ({"complaint_received_on": None}, "contact_entity_first"),
        ({"as_of": "2026-12-01"}, "waiting_period"),
        ({"as_of": "2026-12-02"}, "timing_window_open_manual_review"),
        ({"applicable_response_days": 60}, "waiting_period"),
        ({"response_period_checked": False}, "manual_review"),
        ({"written_complaint_and_proof": False}, "manual_review"),
        ({"entity_covered": False}, "manual_review"),
        ({"parallel_adjudication": True}, "manual_review"),
        ({"other_maintainability_confirmed": None}, "manual_review"),
        (
            {"complaint_received_on": "2026-07-01"},
            "timing_window_expired_manual_review",
        ),
        (
            {
                "complaint_received_on": "2026-07-01",
                "last_communication_on": "2026-12-10",
            },
            "timing_window_open_manual_review",
        ),
        (
            {
                "reply_received_on": "2026-11-05",
                "dissatisfied_with_reply": True,
                "as_of": "2026-11-06",
            },
            "timing_window_open_manual_review",
        ),
        (
            {"reply_received_on": "2026-11-05", "dissatisfied_with_reply": False},
            "satisfied",
        ),
        ({"reply_received_on": "2026-11-05"}, "manual_review"),
        ({"as_of": "2026-06-30"}, "outside_supported_scheme"),
        ({"existing_ombudsman_complaint_on": "2026-06-30"}, "outside_supported_scheme"),
    ],
)
def test_escalation_assessment(client, changes, status):
    response = client.post("/api/v1/regulatory/escalation", json=escalation(**changes))
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["status"] == status
    assert result["automatic_eligibility_determination"] is False
    assert result["source"]["id"] == "rbi-ios-2026"


@pytest.mark.parametrize(
    "changes",
    [
        {"reply_received_on": "2026-10-01"},
        {"complaint_received_on": "2026-12-21"},
        {"dissatisfied_with_reply": True},
        {"applicable_response_days": 29},
        {"written_complaint_and_proof": "yes"},
    ],
)
def test_escalation_invalid_inputs(client, changes):
    assert (
        client.post(
            "/api/v1/regulatory/escalation", json=escalation(**changes)
        ).status_code
        == 422
    )


def test_escalation_inclusive_filing_boundary(client):
    # Receipt 1 July + 30 days = 31 July; +90 = 29 October.
    body = escalation(complaint_received_on="2026-07-01", as_of="2026-10-29")
    result = client.post("/api/v1/regulatory/escalation", json=body).json()
    assert (
        result["filing_deadline"] == "2026-10-29"
        and result["status"] == "timing_window_open_manual_review"
    )
    body["as_of"] = "2026-10-30"
    assert (
        client.post("/api/v1/regulatory/escalation", json=body).json()["status"]
        == "timing_window_expired_manual_review"
    )


def test_config_overlap_is_rejected_and_rate_is_data_driven(client):
    catalog = load_catalog()
    bad = catalog.model_dump(mode="json")
    bad["rules"].append({**deepcopy(bad["rules"][0]), "id": "duplicate-interval"})
    with pytest.raises(ValueError):
        RuleCatalog.model_validate(bad)
    from app.models.regulatory import EvaluationInput
    from app.services.regulatory import RegulatoryEngine

    changed = catalog.model_copy(deep=True)
    changed.rules[0].compensation_rate_paise_per_day = 12345
    # Test-only catalog change demonstrates that the algorithm reads the rate, not a hardcoded amount.
    assert (
        RegulatoryEngine(changed)
        .evaluate(EvaluationInput(**example()))
        .estimated_compensation_paise
        == 24690
    )


def test_config_conditions_are_enforced_and_unknown_keys_rejected():
    from app.models.regulatory import EvaluationInput
    from app.services.regulatory import RegulatoryEngine

    data = load_catalog().model_dump(mode="json")
    data["rules"][0]["eligibility_conditions"]["unreviewed_condition"] = True
    with pytest.raises(ValueError, match="eligibility condition"):
        RuleCatalog.model_validate(data)
    changed = load_catalog().model_copy(deep=True)
    changed.rules[0].eligibility_conditions["account_debited"] = False
    assessment = RegulatoryEngine(changed).evaluate(EvaluationInput(**example()))
    assert assessment.eligibility == "ineligible"
    assert assessment.estimated_compensation_paise is None
