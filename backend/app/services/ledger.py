from copy import deepcopy
from datetime import timedelta
from typing import Callable, TypeVar
from uuid import uuid4
from app.core.clock import DemoClock
from app.db.repository import LedgerRepository, LedgerState
from app.models.ledger import (
    Transaction,
    TransactionView,
    TransactionPage,
    Refund,
    Dispute,
    TransactionEvent,
    PaymentStatus,
    RefundStatus,
    DisputeStatus,
    Scenario,
    CreateTransaction,
    CreateRefund,
    TransitionRefund,
    CreateDispute,
    TransitionDispute,
    ResetDemo,
    Dashboard,
    ActivityBucket,
    RecentActivity,
    WorkspaceSnapshot,
    Request,
)
from app.services.errors import DomainError
from app.services.seed import seed_state

T = TypeVar("T")
ACTIVE_REFUNDS = {RefundStatus.PENDING, RefundStatus.PROCESSING}
REFUND_TRANSITIONS = {
    RefundStatus.PENDING: {RefundStatus.PROCESSING, RefundStatus.FAILED},
    RefundStatus.PROCESSING: {RefundStatus.COMPLETED, RefundStatus.FAILED},
    RefundStatus.COMPLETED: set(),
    RefundStatus.FAILED: set(),
}
DISPUTE_TRANSITIONS = {
    DisputeStatus.OPEN: {
        DisputeStatus.UNDER_REVIEW,
        DisputeStatus.RESOLVED,
        DisputeStatus.REJECTED,
    },
    DisputeStatus.UNDER_REVIEW: {DisputeStatus.RESOLVED, DisputeStatus.REJECTED},
    DisputeStatus.RESOLVED: set(),
    DisputeStatus.REJECTED: set(),
}


class LedgerService:
    def __init__(self, repository: LedgerRepository, clock: DemoClock | None = None):
        self.repository = repository
        self.clock = clock or DemoClock()

    def _mutate(
        self, scope: str, request: Request, action: Callable[[LedgerState], T]
    ) -> T:
        key = str(request.operation_id)
        signature = scope + ":" + request.model_dump_json()

        def apply(state):
            if key in state.operations:
                previous, result = state.operations[key]
                if previous != signature:
                    raise DomainError(
                        "operation_conflict",
                        "Operation ID was already used for a different request.",
                    )
                return deepcopy(result)
            state.revision += 1
            result = action(state)
            state.operations[key] = (signature, deepcopy(result))
            return deepcopy(result)

        return self.repository.run(apply)

    def _event(
        self, state, tx, entity_id, entity_type, title, to_status, from_status=None
    ):
        state.tick += 1
        timestamp = self.clock.at(state.tick)
        tx.updated_at = timestamp
        state.events.append(
            TransactionEvent(
                id=str(uuid4()),
                transaction_id=tx.id,
                entity_id=entity_id,
                entity_type=entity_type,
                timestamp=timestamp,
                title=title,
                description="Simulated state change. No real payment or regulatory deadline is implied.",
                from_status=from_status,
                to_status=to_status,
            )
        )
        return timestamp

    @staticmethod
    def _get(items: dict, key: str, label: str):
        if key not in items:
            raise DomainError("not_found", f"{label} not found.", 404)
        return items[key]

    def _view(self, state: LedgerState, tx: Transaction) -> TransactionView:
        refunds = [r for r in state.refunds.values() if r.transaction_id == tx.id]
        disputes = [d for d in state.disputes.values() if d.transaction_id == tx.id]
        recovered = sum(
            r.amount_paise for r in refunds if r.status == RefundStatus.COMPLETED
        )
        pending = sum(r.amount_paise for r in refunds if r.status in ACTIVE_REFUNDS)
        active_dates = [r.expected_date for r in refunds if r.status in ACTIVE_REFUNDS]
        overdue = any(day < self.clock.today for day in active_dates)
        display = (
            "Pending"
            if pending
            else "Recovered"
            if recovered and recovered == tx.debited_paise
            else "Partial"
            if recovered
            else "Failed"
            if tx.payment_status == PaymentStatus.FAILED
            else "Completed"
        )
        return TransactionView(
            **tx.model_dump(),
            refunds=refunds,
            disputes=disputes,
            events=[e for e in state.events if e.transaction_id == tx.id],
            recovered_paise=recovered,
            pending_paise=pending,
            refundable_paise=tx.debited_paise - recovered - pending,
            overdue=overdue,
            requires_attention=overdue
            or (
                tx.payment_status == PaymentStatus.FAILED
                and recovered < tx.debited_paise
            ),
            display_status=display,
            expected_date=min(active_dates) if active_dates else None,
        )

    def create_transaction(self, request: CreateTransaction) -> TransactionView:
        def action(state):
            if request.date > self.clock.today or request.date.year < 2020:
                raise DomainError(
                    "invalid_date",
                    "Date must be between 2020-01-01 and the displayed demo date.",
                    422,
                )
            if any(
                t.reference.lower() == request.reference.lower()
                for t in state.transactions.values()
            ):
                raise DomainError(
                    "duplicate_reference", "This transaction reference already exists."
                )
            if request.scenario == Scenario.PARTIAL_REFUND and request.amount_paise < 2:
                raise DomainError(
                    "invalid_partial",
                    "A partial refund scenario requires at least two paise.",
                    422,
                )
            failed = request.scenario in {
                Scenario.FAILED_DEBIT,
                Scenario.FAILED_NO_DEBIT,
            }
            tx = Transaction(
                id=str(uuid4()),
                reference=request.reference,
                merchant=request.merchant,
                amount_paise=request.amount_paise,
                debited_paise=0
                if request.scenario == Scenario.FAILED_NO_DEBIT
                else request.amount_paise,
                method=request.method,
                payment_status=PaymentStatus.FAILED
                if failed
                else PaymentStatus.SUCCEEDED,
                scenario=request.scenario,
                date=request.date,
                reported_time=request.reported_time,
                failure_context=request.failure_context,
                created_at=self.clock.at(state.tick + 1),
                updated_at=self.clock.at(state.tick + 1),
            )
            state.transactions[tx.id] = tx
            self._event(
                state,
                tx,
                tx.id,
                "transaction",
                "Transaction recorded",
                tx.payment_status,
            )
            if request.scenario in {
                Scenario.REFUND_PENDING,
                Scenario.REFUND_COMPLETED,
                Scenario.PARTIAL_REFUND,
            }:
                amount = (
                    tx.amount_paise // 2
                    if request.scenario == Scenario.PARTIAL_REFUND
                    else tx.amount_paise
                )
                refund = self._new_refund(state, tx, amount)
                if request.scenario != Scenario.REFUND_PENDING:
                    self._change_refund(state, refund, RefundStatus.PROCESSING)
                    self._change_refund(state, refund, RefundStatus.COMPLETED)
            return self._view(state, tx)

        return self._mutate("transaction:create", request, action)

    def _new_refund(self, state, tx, amount):
        if amount > self._view(state, tx).refundable_paise:
            raise DomainError(
                "insufficient_refundable_balance",
                "Refund exceeds the unreserved debited balance.",
            )
        identity = str(uuid4())
        timestamp = self._event(
            state, tx, identity, "refund", "Refund requested", RefundStatus.PENDING
        )
        refund = Refund(
            id=identity,
            reference=f"RF-{identity}",
            transaction_id=tx.id,
            amount_paise=amount,
            status=RefundStatus.PENDING,
            expected_date=self.clock.today + timedelta(days=3),
            created_at=timestamp,
            updated_at=timestamp,
        )
        state.refunds[identity] = refund
        return refund

    def create_refund(self, transaction_id: str, request: CreateRefund) -> Refund:
        return self._mutate(
            f"refund:create:{transaction_id}",
            request,
            lambda state: self._new_refund(
                state,
                self._get(state.transactions, transaction_id, "Transaction"),
                request.amount_paise,
            ),
        )

    def _change_refund(self, state, refund, target):
        if target not in REFUND_TRANSITIONS[refund.status]:
            raise DomainError(
                "invalid_transition",
                f"Cannot transition refund from {refund.status} to {target}.",
            )
        tx = self._get(state.transactions, refund.transaction_id, "Transaction")
        if target == RefundStatus.COMPLETED:
            # Recheck while holding the same lock that protects all reservations.
            other = sum(
                r.amount_paise
                for r in state.refunds.values()
                if r.transaction_id == tx.id
                and r.id != refund.id
                and r.status == RefundStatus.COMPLETED
            )
            if other + refund.amount_paise > tx.debited_paise:
                raise DomainError(
                    "excessive_refund", "Completed refunds cannot exceed the debit."
                )
        timestamp = self._event(
            state,
            tx,
            refund.id,
            "refund",
            {
                RefundStatus.PROCESSING: "Refund processing",
                RefundStatus.COMPLETED: "Refund recovered",
                RefundStatus.FAILED: "Refund failed",
            }[target],
            target,
            refund.status,
        )
        refund.status = target
        refund.updated_at = timestamp
        if target == RefundStatus.COMPLETED:
            refund.completed_at = timestamp
        return refund

    def transition_refund(self, refund_id: str, request: TransitionRefund) -> Refund:
        return self._mutate(
            f"refund:transition:{refund_id}",
            request,
            lambda state: self._change_refund(
                state, self._get(state.refunds, refund_id, "Refund"), request.status
            ),
        )

    def create_dispute(self, transaction_id: str, request: CreateDispute) -> Dispute:
        def action(state):
            tx = self._get(state.transactions, transaction_id, "Transaction")
            view = self._view(state, tx)
            if tx.debited_paise <= view.recovered_paise:
                raise DomainError(
                    "ineligible_dispute",
                    "A dispute requires an unrecovered simulated debit.",
                )
            if any(
                d.status in {DisputeStatus.OPEN, DisputeStatus.UNDER_REVIEW}
                for d in view.disputes
            ):
                raise DomainError(
                    "duplicate_dispute",
                    "An active dispute already exists for this transaction.",
                )
            identity = str(uuid4())
            timestamp = self._event(
                state, tx, identity, "dispute", "Dispute opened", DisputeStatus.OPEN
            )
            dispute = Dispute(
                id=identity,
                reference=f"DSP-{identity}",
                transaction_id=tx.id,
                reason=request.reason,
                status=DisputeStatus.OPEN,
                created_at=timestamp,
                updated_at=timestamp,
            )
            state.disputes[identity] = dispute
            return dispute

        return self._mutate(f"dispute:create:{transaction_id}", request, action)

    def transition_dispute(
        self, dispute_id: str, request: TransitionDispute
    ) -> Dispute:
        def action(state):
            dispute = self._get(state.disputes, dispute_id, "Dispute")
            if request.status not in DISPUTE_TRANSITIONS[dispute.status]:
                raise DomainError(
                    "invalid_transition",
                    f"Cannot transition dispute from {dispute.status} to {request.status}.",
                )
            tx = self._get(state.transactions, dispute.transaction_id, "Transaction")
            dispute.updated_at = self._event(
                state,
                tx,
                dispute.id,
                "dispute",
                "Dispute status changed",
                request.status,
                dispute.status,
            )
            dispute.status = request.status
            return dispute

        return self._mutate(f"dispute:transition:{dispute_id}", request, action)

    def transaction(self, identity: str) -> TransactionView:
        with self.repository.unit_of_work() as state:
            return self._view(
                state, self._get(state.transactions, identity, "Transaction")
            ).model_copy(deep=True)

    def list_transactions(
        self,
        *,
        search="",
        status=None,
        method=None,
        date_from=None,
        date_to=None,
        payment_status=None,
        attention=False,
        sort="date",
        order="desc",
        page=1,
        page_size=8,
    ) -> TransactionPage:
        if date_from and date_to and date_from > date_to:
            raise DomainError(
                "invalid_date_range", "From date must be on or before To date.", 422
            )
        with self.repository.unit_of_work() as state:
            views = [self._view(state, t) for t in state.transactions.values()]
            filtered = [
                t
                for t in views
                if search.strip().lower() in t.reference.lower()
                and (not status or t.display_status == status)
                and (not method or t.method == method)
                and (not date_from or t.date >= date_from)
                and (not date_to or t.date <= date_to)
                and (not payment_status or t.payment_status == payment_status)
                and (not attention or t.requires_attention)
            ]
            key = {"amount": "amount_paise", "status": "display_status"}.get(sort, sort)
            filtered.sort(
                key=lambda t: (getattr(t, key), t.id), reverse=order == "desc"
            )
            return TransactionPage(
                items=filtered[(page - 1) * page_size : page * page_size],
                total=len(filtered),
                page=page,
                page_size=page_size,
            ).model_copy(deep=True)

    def refunds(self):
        with self.repository.unit_of_work() as state:
            return deepcopy(list(state.refunds.values()))

    def refund(self, identity):
        with self.repository.unit_of_work() as state:
            return self._get(state.refunds, identity, "Refund").model_copy(deep=True)

    def disputes(self):
        with self.repository.unit_of_work() as state:
            return deepcopy(list(state.disputes.values()))

    def dispute(self, identity):
        with self.repository.unit_of_work() as state:
            return self._get(state.disputes, identity, "Dispute").model_copy(deep=True)

    def _dashboard(self, state, views):
        deadlines = sorted(
            [t for t in views if t.pending_paise], key=lambda t: (t.expected_date, t.id)
        )
        # Labelled fixed periods are part of the demo, not rolling regulatory windows.
        periods = [
            ("01-07 Dec", "2026-12-01", "2026-12-07"),
            ("08-14 Dec", "2026-12-08", "2026-12-14"),
            ("15-20 Dec", "2026-12-15", "2026-12-20"),
        ]
        activity = [
            ActivityBucket(
                label=label,
                recovered_paise=sum(
                    r.amount_paise
                    for r in state.refunds.values()
                    if r.completed_at
                    and start <= r.completed_at.date().isoformat() <= end
                ),
            )
            for label, start, end in periods
        ]
        events = sorted(state.events, key=lambda e: e.timestamp, reverse=True)[:5]
        return Dashboard(
            demo_date=self.clock.today,
            demo_timestamp=self.clock.at(state.tick),
            pending_paise=sum(t.pending_paise for t in views),
            recovered_paise=sum(t.recovered_paise for t in views),
            pending_count=sum(t.pending_paise > 0 for t in views),
            open_disputes=sum(
                d.status in {DisputeStatus.OPEN, DisputeStatus.UNDER_REVIEW}
                for d in state.disputes.values()
            ),
            overdue_count=sum(t.overdue for t in views),
            transaction_count=len(views),
            upcoming_deadlines=[t for t in deadlines if not t.overdue],
            overdue_cases=[t for t in deadlines if t.overdue],
            attention=[t for t in views if t.requires_attention],
            refund_activity=activity,
            recent_transactions=sorted(views, key=lambda t: t.created_at, reverse=True)[
                :5
            ],
            recent_activity=[
                RecentActivity(
                    event=e,
                    transaction_id=e.transaction_id,
                    merchant=state.transactions[e.transaction_id].merchant,
                    amount_paise=state.transactions[e.transaction_id].amount_paise,
                )
                for e in events
            ],
        )

    def _snapshot(self, state):
        views = [self._view(state, t) for t in state.transactions.values()]
        return WorkspaceSnapshot(
            revision=state.revision,
            transactions=views,
            refunds=list(state.refunds.values()),
            disputes=list(state.disputes.values()),
            dashboard=self._dashboard(state, views),
        ).model_copy(deep=True)

    def snapshot(self) -> WorkspaceSnapshot:
        with self.repository.unit_of_work() as state:
            return self._snapshot(state)

    def reset(self, request: ResetDemo) -> WorkspaceSnapshot:
        def action(state):
            fresh = seed_state()
            state.transactions = fresh.transactions
            state.refunds = fresh.refunds
            state.disputes = fresh.disputes
            state.events = fresh.events
            state.tick = 0
            # Retain operation receipts for this process so delayed retries cannot reapply an old reset/mutation.
            return self._snapshot(state)

        return self._mutate("demo:reset", request, action)
