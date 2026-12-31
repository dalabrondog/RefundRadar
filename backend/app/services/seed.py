from datetime import date, datetime, time, timezone
from app.db.repository import LedgerState
from app.models.ledger import (
    Transaction,
    Refund,
    Dispute,
    TransactionEvent,
    PaymentMethod,
    PaymentStatus,
    RefundStatus,
    DisputeStatus,
    Scenario,
)

# The Phase 2 sample references, merchants and values now belong to the backend.
# Legacy wallet/net-banking examples are mapped to supported fictional instruments.
ROWS = [
    (
        "IRCTC",
        245000,
        "UPI Merchant",
        "2026-12-08",
        "Pending",
        "2026-12-18",
        "DSP-DEMO-104",
    ),
    (
        "Myntra",
        329900,
        "Credit card",
        "2026-12-12",
        "Pending",
        "2026-12-19",
        "DSP-DEMO-105",
    ),
    ("Swiggy", 68400, "UPI Merchant", "2026-12-17", "Pending", "2026-12-21", None),
    (
        "Amazon India",
        849900,
        "Credit card",
        "2026-12-15",
        "Pending",
        "2026-12-22",
        "DSP-DEMO-106",
    ),
    ("Metro recharge", 50000, "UPI P2P", "2026-12-18", "Failed", None, None),
    ("BookMyShow", 126000, "UPI Merchant", "2026-12-16", "Pending", "2026-12-23", None),
    (
        "BigBasket",
        182000,
        "UPI Merchant",
        "2026-12-03",
        "Recovered",
        "2026-12-07",
        None,
    ),
    ("Croma", 699900, "Debit card", "2026-12-04", "Recovered", "2026-12-11", None),
    ("Airtel", 79900, "UPI Merchant", "2026-12-10", "Recovered", "2026-12-16", None),
    ("DMart", 214000, "UPI Merchant", "2026-12-19", "Completed", None, None),
    ("Uber", 34600, "Debit card", "2026-12-18", "Completed", None, None),
    ("Zomato", 45900, "UPI Merchant", "2026-12-19", "Pending", "2026-12-24", None),
]


def seed_state() -> LedgerState:
    state = LedgerState()
    for i, (merchant, amount, method, day, status, deadline, dispute_ref) in enumerate(
        ROWS, 1
    ):
        tx_id = f"demo-{i}"
        created = datetime.combine(
            date.fromisoformat(day), time(10), tzinfo=timezone.utc
        )
        scenario = {
            "Pending": Scenario.REFUND_PENDING,
            "Recovered": Scenario.REFUND_COMPLETED,
            "Failed": Scenario.FAILED_DEBIT,
            "Completed": Scenario.SUCCESS,
        }[status]
        tx = Transaction(
            id=tx_id,
            reference=f"RR-DEMO-{102400 + i}",
            merchant=merchant,
            amount_paise=amount,
            debited_paise=amount,
            method=PaymentMethod(method),
            payment_status=PaymentStatus.FAILED
            if status == "Failed"
            else PaymentStatus.SUCCEEDED,
            scenario=scenario,
            date=date.fromisoformat(day),
            created_at=created,
            updated_at=created,
        )
        state.transactions[tx_id] = tx

        def event(
            entity_id,
            entity_type,
            title,
            to_status,
            timestamp=created,
            from_status=None,
        ):
            state.events.append(
                TransactionEvent(
                    id=f"seed-event-{len(state.events) + 1}",
                    transaction_id=tx_id,
                    entity_id=entity_id,
                    entity_type=entity_type,
                    timestamp=timestamp,
                    title=title,
                    description="Synthetic demo event. No bank or payment provider is contacted.",
                    from_status=from_status,
                    to_status=to_status,
                )
            )

        event(tx_id, "transaction", "Transaction recorded", tx.payment_status)
        if deadline:
            refund_id = f"seed-refund-{i}"
            completed = (
                datetime.combine(
                    date.fromisoformat(deadline), time(11), tzinfo=timezone.utc
                )
                if status == "Recovered"
                else None
            )
            refund = Refund(
                id=refund_id,
                reference=f"RF-DEMO-{i:04d}",
                transaction_id=tx_id,
                amount_paise=amount,
                status=RefundStatus.COMPLETED if completed else RefundStatus.PENDING,
                expected_date=date.fromisoformat(deadline),
                created_at=created,
                updated_at=completed or created,
                completed_at=completed,
            )
            state.refunds[refund_id] = refund
            event(refund_id, "refund", "Refund requested", "pending")
            if completed:
                event(
                    refund_id,
                    "refund",
                    "Refund processing",
                    "processing",
                    created,
                    "pending",
                )
                event(
                    refund_id,
                    "refund",
                    "Refund recovered",
                    "completed",
                    completed,
                    "processing",
                )
                tx.updated_at = completed
        if dispute_ref:
            dispute = Dispute(
                id=f"seed-dispute-{i}",
                reference=dispute_ref,
                transaction_id=tx_id,
                reason="Demo refund has not arrived.",
                status=DisputeStatus.OPEN,
                created_at=created,
                updated_at=created,
            )
            state.disputes[dispute.id] = dispute
            event(dispute.id, "dispute", "Dispute opened", "open")
    return state
