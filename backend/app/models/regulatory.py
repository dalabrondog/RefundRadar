from datetime import date
from typing import Literal, Annotated
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    AwareDatetime,
    model_validator,
    StrictBool,
)
from app.models.ledger import FailureContext, Paise, PositivePaise


class RegulatoryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EvaluationInput(RegulatoryRequest):
    payment_method: str = Field(min_length=1, max_length=40)
    payment_status: Literal["succeeded", "failed", "unknown"]
    amount_paise: PositivePaise
    debited_paise: Paise
    transaction_date: date | None = None
    transaction_at: AwareDatetime | None = None
    facts: FailureContext = Field(default_factory=FailureContext)
    as_of: date | None = None
    resolution_status: Literal["unresolved", "full_reversal", "partial", "unknown"] = (
        "unresolved"
    )
    resolved_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def coherent_input(self):
        if (self.transaction_date is None) == (self.transaction_at is None):
            raise ValueError(
                "Supply exactly one of transaction_date or an offset-aware transaction_at."
            )
        if self.debited_paise > self.amount_paise:
            raise ValueError("Debit cannot exceed the original payment amount.")
        if (self.resolution_status == "full_reversal") != (
            self.resolved_at is not None
        ):
            raise ValueError(
                "A full reversal requires resolved_at; other resolution states must omit it."
            )
        if (
            self.transaction_at
            and self.resolved_at
            and self.resolved_at < self.transaction_at
        ):
            raise ValueError(
                "Resolution cannot occur before the transaction timestamp."
            )
        return self


class RuleSource(BaseModel):
    id: str
    title: str
    url: str
    reference: str
    published_on: date
    effective_from: date
    effective_to: date | None
    verified_on: date
    locators: list[str]
    notes: str


class RegulatoryRule(BaseModel):
    id: str
    payment_methods: list[str]
    failure_scenario: str
    eligibility_conditions: dict[str, bool | str]
    deadline_calendar_days: Annotated[int, Field(ge=0)]
    compensation_rate_paise_per_day: Paise
    effective_from: date
    effective_to: date | None
    source_id: str
    official_source_url: str
    circular_reference: str
    locator: str
    verified_on: date


class EvaluationResult(BaseModel):
    eligibility: Literal["supported", "ineligible", "unsupported", "manual_review"]
    reason: str
    rule: RegulatoryRule | None = None
    source: RuleSource | None = None
    transaction_date: date
    as_of: date
    timezone: str
    reversal_deadline: date | None = None
    resolved_date: date | None = None
    overdue_calendar_days: int | None = None
    estimated_compensation_paise: Paise | None = None
    final_estimated_compensation_paise: Paise | None = None
    principal_paise: Paise
    accrual_stopped: bool = False
    explanation: list[str]
    caveats: list[str]
    catalog_version: str


class DraftRequest(RegulatoryRequest):
    as_of: date | None = None


class ComplaintDraft(BaseModel):
    transaction_id: str
    text: str
    evaluation: EvaluationResult
    generated_for_date: date
    sent: Literal[False] = False


class EscalationInput(RegulatoryRequest):
    as_of: date | None = None
    complaint_received_on: date | None = None
    written_complaint_and_proof: StrictBool | None = None
    entity_covered: StrictBool | None = None
    response_period_checked: StrictBool | None = None
    applicable_response_days: (
        Annotated[int, Field(strict=True, ge=30, le=3650)] | None
    ) = None
    reply_received_on: date | None = None
    dissatisfied_with_reply: StrictBool | None = None
    last_communication_on: date | None = None
    parallel_adjudication: StrictBool | None = None
    other_maintainability_confirmed: StrictBool | None = None
    existing_ombudsman_complaint_on: date | None = None


class EscalationResult(BaseModel):
    status: Literal[
        "contact_entity_first",
        "waiting_period",
        "timing_window_open_manual_review",
        "timing_window_expired_manual_review",
        "manual_review",
        "outside_supported_scheme",
        "satisfied",
    ]
    as_of: date
    response_deadline: date | None = None
    filing_deadline: date | None = None
    explanation: list[str]
    source: RuleSource
    guidance_url: str = "https://cms.rbi.org.in"
    automatic_eligibility_determination: Literal[False] = False
