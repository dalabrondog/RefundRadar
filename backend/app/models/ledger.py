from datetime import date, datetime
from enum import StrEnum
from typing import Annotated, Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field

Paise = Annotated[int, Field(strict=True, ge=0)]
PositivePaise = Annotated[int, Field(strict=True, gt=0, le=1_000_000_000)]


class PaymentMethod(StrEnum):
    UPI_P2P = "UPI P2P"
    UPI_MERCHANT = "UPI Merchant"
    DEBIT_CARD = "Debit card"
    CREDIT_CARD = "Credit card"
    ATM = "ATM"
    CARD_TRANSFER = "Card transfer"


class FailureContext(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    failure_scenario: Literal[
        "beneficiary_not_credited",
        "merchant_confirmation_missing",
        "cash_not_dispensed",
        "ordinary_merchant_refund",
        "unknown",
    ] = "unknown"
    domestic: bool | None = None
    customer_fault: bool | None = None


class PaymentStatus(StrEnum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class RefundStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class DisputeStatus(StrEnum):
    OPEN = "open"
    UNDER_REVIEW = "under_review"
    RESOLVED = "resolved"
    REJECTED = "rejected"


class Scenario(StrEnum):
    SUCCESS = "successful_payment"
    FAILED_NO_DEBIT = "failed_without_debit"
    FAILED_DEBIT = "failed_with_debit"
    REFUND_PENDING = "refund_pending"
    REFUND_COMPLETED = "refund_completed"
    PARTIAL_REFUND = "partial_refund"


class Entity(BaseModel):
    model_config = ConfigDict(validate_assignment=True)


class Transaction(Entity):
    source: Literal["internal_simulation"] = "internal_simulation"
    id: str
    reference: str
    merchant: str
    amount_paise: PositivePaise
    debited_paise: Paise
    method: PaymentMethod
    payment_status: PaymentStatus
    scenario: Scenario
    date: date
    reported_time: Annotated[str, Field(pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d$")] | None = None
    created_at: datetime
    updated_at: datetime
    currency: Literal["INR"] = "INR"
    failure_context: FailureContext | None = None


class Refund(Entity):
    id: str
    reference: str
    transaction_id: str
    amount_paise: PositivePaise
    status: RefundStatus
    expected_date: date
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None = None


class Dispute(Entity):
    id: str
    reference: str
    transaction_id: str
    reason: str
    status: DisputeStatus
    created_at: datetime
    updated_at: datetime


class TransactionEvent(Entity):
    id: str
    transaction_id: str
    entity_id: str
    entity_type: Literal["transaction", "refund", "dispute"]
    timestamp: datetime
    title: str
    description: str
    from_status: str | None = None
    to_status: str


class TransactionView(Transaction):
    refunds: list[Refund]
    disputes: list[Dispute]
    events: list[TransactionEvent]
    recovered_paise: Paise
    pending_paise: Paise
    refundable_paise: Paise
    overdue: bool
    requires_attention: bool
    # Presentation summary only; independent domain states above remain authoritative.
    display_status: Literal["Pending", "Recovered", "Partial", "Failed", "Completed"]
    expected_date: date | None


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class CreateTransaction(Request):
    operation_id: UUID
    reference: Annotated[str, Field(pattern=r"^[A-Za-z0-9-]{6,40}$")]
    merchant: Annotated[str, Field(min_length=2, max_length=80)]
    amount_paise: PositivePaise
    method: PaymentMethod
    scenario: Scenario
    date: date
    reported_time: Annotated[str, Field(pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d$")] | None = None
    failure_context: FailureContext | None = None


class CreateRefund(Request):
    operation_id: UUID
    amount_paise: PositivePaise


class TransitionRefund(Request):
    operation_id: UUID
    status: RefundStatus


class CreateDispute(Request):
    operation_id: UUID
    reason: Annotated[str, Field(min_length=5, max_length=500)]


class TransitionDispute(Request):
    operation_id: UUID
    status: DisputeStatus


class ResetDemo(Request):
    operation_id: UUID


class TransactionPage(BaseModel):
    items: list[TransactionView]
    total: int
    page: int
    page_size: int


class ActivityBucket(BaseModel):
    label: str
    recovered_paise: Paise


class RecentActivity(BaseModel):
    event: TransactionEvent
    transaction_id: str
    merchant: str
    amount_paise: Paise


class Dashboard(BaseModel):
    demo_date: date
    demo_timestamp: datetime
    pending_paise: Paise
    recovered_paise: Paise
    pending_count: int
    open_disputes: int
    overdue_count: int
    transaction_count: int
    upcoming_deadlines: list[TransactionView]
    overdue_cases: list[TransactionView]
    attention: list[TransactionView]
    refund_activity: list[ActivityBucket]
    recent_transactions: list[TransactionView]
    recent_activity: list[RecentActivity]


class WorkspaceSnapshot(BaseModel):
    revision: int
    transactions: list[TransactionView]
    refunds: list[Refund]
    disputes: list[Dispute]
    dashboard: Dashboard


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: list[dict] = Field(default_factory=list)


class ErrorResponse(BaseModel):
    error: ErrorDetail
