import csv
from datetime import date
from io import StringIO
from typing import Annotated, Literal
from fastapi import APIRouter, Query
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field
from app.models.ledger import (
    PaymentMethod,
    PaymentStatus,
    TransactionView,
    TransactionPage,
    CreateTransaction,
    CreateRefund,
    TransitionRefund,
    CreateDispute,
    TransitionDispute,
    Refund,
    Dispute,
    TransactionEvent,
    Dashboard,
    WorkspaceSnapshot,
    ResetDemo,
    ErrorResponse,
)
from app.services.ledger import LedgerService


class TransactionQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    search: str = Field(default="", max_length=80)
    status: Literal["Pending", "Recovered", "Partial", "Failed", "Completed"] | None = (
        None
    )
    method: PaymentMethod | None = None
    payment_status: PaymentStatus | None = None
    date_from: date | None = None
    date_to: date | None = None
    attention: bool = False
    sort: Literal["date", "amount", "reference", "merchant", "status", "method"] = (
        "date"
    )
    order: Literal["asc", "desc"] = "desc"
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=8, ge=1, le=100)


def create_ledger_router(service: LedgerService) -> APIRouter:
    router = APIRouter(
        tags=["simulation"],
        responses={
            404: {"model": ErrorResponse},
            409: {"model": ErrorResponse},
            422: {"model": ErrorResponse},
        },
    )

    @router.get("/transactions", response_model=TransactionPage)
    def transactions(query: Annotated[TransactionQuery, Query()]):
        """Server-side search, filtering, stable sorting and pagination of synthetic payments."""
        return service.list_transactions(**query.model_dump())

    @router.get(
        "/transactions/export.csv",
        response_class=Response,
        responses={200: {"content": {"text/csv": {}}}},
    )
    def export_transactions(query: Annotated[TransactionQuery, Query()]):
        """Export ALL matching records; page and page_size do not limit the export."""
        filters = query.model_dump()
        filters.update(page=1, page_size=2**31 - 1)
        records = service.list_transactions(**filters).items
        output = StringIO(newline="")
        writer = csv.writer(output)
        writer.writerow(
            [
                "Reference",
                "Merchant",
                "Amount INR",
                "Method",
                "Date",
                "Payment status",
                "Refund summary",
                "Recovered INR",
                "Remaining refundable INR",
            ]
        )

        def money(paise):
            return f"{paise // 100}.{paise % 100:02d}"

        def safe(text):
            return (
                "'" + text
                if text.lstrip().startswith(("=", "+", "-", "@"))
                or text.startswith(("\t", "\r"))
                else text
            )

        for t in records:
            writer.writerow(
                [
                    safe(t.reference),
                    safe(t.merchant),
                    money(t.amount_paise),
                    t.method,
                    t.date,
                    t.payment_status,
                    t.display_status,
                    money(t.recovered_paise),
                    money(t.refundable_paise),
                ]
            )
        return Response(
            content="\ufeff" + output.getvalue(),
            media_type="text/csv",
            headers={
                "Content-Disposition": "attachment; filename=refundradar-demo-transactions.csv"
            },
        )

    @router.get("/transactions/{transaction_id}", response_model=TransactionView)
    def transaction(transaction_id: str):
        return service.transaction(transaction_id)

    @router.post("/transactions", response_model=TransactionView, status_code=201)
    def create_transaction(request: CreateTransaction):
        return service.create_transaction(request)

    @router.get(
        "/transactions/{transaction_id}/events", response_model=list[TransactionEvent]
    )
    def events(transaction_id: str):
        return service.transaction(transaction_id).events

    @router.post(
        "/transactions/{transaction_id}/refunds", response_model=Refund, status_code=201
    )
    def create_refund(transaction_id: str, request: CreateRefund):
        return service.create_refund(transaction_id, request)

    @router.get("/refunds", response_model=list[Refund])
    def refunds():
        return service.refunds()

    @router.get("/refunds/{refund_id}", response_model=Refund)
    def refund(refund_id: str):
        return service.refund(refund_id)

    @router.post("/refunds/{refund_id}/transitions", response_model=Refund)
    def transition_refund(refund_id: str, request: TransitionRefund):
        return service.transition_refund(refund_id, request)

    @router.get("/disputes", response_model=list[Dispute])
    def disputes():
        return service.disputes()

    @router.get("/disputes/{dispute_id}", response_model=Dispute)
    def dispute(dispute_id: str):
        return service.dispute(dispute_id)

    @router.post(
        "/transactions/{transaction_id}/disputes",
        response_model=Dispute,
        status_code=201,
    )
    def create_dispute(transaction_id: str, request: CreateDispute):
        return service.create_dispute(transaction_id, request)

    @router.post("/disputes/{dispute_id}/transitions", response_model=Dispute)
    def transition_dispute(dispute_id: str, request: TransitionDispute):
        return service.transition_dispute(dispute_id, request)

    @router.get("/dashboard", response_model=Dashboard)
    def dashboard():
        return service.snapshot().dashboard

    @router.get("/workspace", response_model=WorkspaceSnapshot)
    def workspace():
        """Atomic cross-page snapshot from a single repository revision."""
        return service.snapshot()

    @router.post("/demo/reset", response_model=WorkspaceSnapshot)
    def reset(request: ResetDemo):
        """Restore this local demo workspace after UI confirmation; retain operation receipts."""
        return service.reset(request)

    return router
