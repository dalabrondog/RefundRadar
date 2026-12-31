from datetime import datetime, timezone
from typing import Annotated, Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field

Money = Annotated[int, Field(strict=True, gt=0, le=1_000_000)]


def now():
    return datetime.now(timezone.utc).isoformat()


class SandboxInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    operation_id: UUID


class CreateSandboxOrder(SandboxInput):
    amount_paise: Money
    label: str = Field(default="Fictional sandbox payment", min_length=2, max_length=80)


class CreateSandboxRefund(SandboxInput):
    amount_paise: Money
    payment_id: str = Field(pattern=r"^pay_[A-Za-z0-9]{1,80}$")


class CheckoutVerification(BaseModel):
    model_config = ConfigDict(extra="forbid")
    razorpay_order_id: str = Field(pattern=r"^order_[A-Za-z0-9]{1,80}$")
    razorpay_payment_id: str = Field(pattern=r"^pay_[A-Za-z0-9]{1,80}$")
    razorpay_signature: str = Field(pattern=r"^[a-fA-F0-9]{64}$")


class SandboxPayment(BaseModel):
    id: str
    amount_paise: int
    status: Literal["created", "authorized", "captured", "failed"]
    refunded_paise: int = 0


class SandboxRefund(BaseModel):
    id: str  # local operation ID until the provider ID is known
    payment_id: str
    amount_paise: int
    receipt: str
    provider_id: str | None = None
    status: Literal["reserved", "pending", "processed", "failed", "uncertain"] = "reserved"


class SandboxEvent(BaseModel):
    id: str
    at: str = Field(default_factory=now)
    title: str
    origin: Literal["application", "razorpay_test_api", "local_signed_replay", "signed_webhook_endpoint", "mocked_test_provider"]


class SandboxOrder(BaseModel):
    id: str
    source: Literal["razorpay_sandbox"] = "razorpay_sandbox"
    test_mode: Literal[True] = True
    evidence: Literal["razorpay_test_api", "mocked_test_provider"]
    label: str
    amount_paise: int
    currency: Literal["INR"] = "INR"
    receipt: str
    provider_order_id: str | None = None
    created_at: str = Field(default_factory=now)
    last_synced_at: str | None = None
    sync: Literal["dispatching", "synchronized", "uncertain", "rejected", "needs_sync"] = "dispatching"
    error: str | None = None
    payments: dict[str, SandboxPayment] = Field(default_factory=dict)
    refunds: dict[str, SandboxRefund] = Field(default_factory=dict)
    events: list[SandboxEvent] = Field(default_factory=list)
    regulatory_note: str = "Merchant-initiated sandbox refunds are not qualifying failed-payment reversals. No regulatory compensation is inferred."


class GatewayOperation(BaseModel):
    id: str
    signature: str
    order_id: str
    kind: Literal["order", "refund"]
    phase: Literal["dispatching", "settled", "uncertain", "rejected"] = "dispatching"


class WebhookReceipt(BaseModel):
    id: str
    digest: str
    event: str
    order_id: str
    origin: str


class SandboxStatus(BaseModel):
    enabled: bool
    credentials_configured: bool
    test_mode_only: Literal[True] = True
    message: str


class CheckoutConfig(BaseModel):
    key_id: str
    order_id: str
    amount_paise: int
    currency: Literal["INR"] = "INR"
    test_mode: Literal[True] = True
    evidence: str


class PaymentBalance(BaseModel):
    refunded_paise: int
    reserved_paise: int
    refundable_paise: int


class SandboxOrderView(SandboxOrder):
    balances: dict[str, PaymentBalance]
