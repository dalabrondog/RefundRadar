from datetime import date, timedelta, timezone
from pathlib import Path
from pydantic import BaseModel, Field, model_validator
from app.core.clock import DemoClock
from app.models.ledger import FailureContext, RefundStatus
from app.models.regulatory import (
    EvaluationInput,
    EvaluationResult,
    RegulatoryRule,
    RuleSource,
    ComplaintDraft,
    EscalationInput,
    EscalationResult,
)
from app.services.errors import DomainError
from app.services.ledger import LedgerService

IST = timezone(timedelta(hours=5, minutes=30), name="Asia/Kolkata")


class EscalationPolicy(BaseModel):
    source_id: str
    effective_from: date
    minimum_response_days: int = Field(ge=1)
    filing_window_days: int = Field(ge=1)
    proof_required: bool
    longer_response_period_must_be_checked: bool


class RuleCatalog(BaseModel):
    schema_version: int
    catalog_version: str
    timezone: str
    sources: list[RuleSource]
    rules: list[RegulatoryRule]
    escalation: EscalationPolicy
    verification_scope: str

    @model_validator(mode="after")
    def validate_catalog(self):
        if self.schema_version != 1 or self.timezone != "Asia/Kolkata":
            raise ValueError("Unsupported rule catalog schema/timezone.")
        sources = {s.id: s for s in self.sources}
        if len(sources) != len(self.sources) or len({r.id for r in self.rules}) != len(
            self.rules
        ):
            raise ValueError("Duplicate rule/source IDs.")
        if self.escalation.source_id not in sources:
            raise ValueError("Missing escalation source.")
        for rule in self.rules:
            condition_types = {
                "domestic": bool,
                "customer_fault": bool,
                "payment_status": str,
                "account_debited": bool,
            }
            if any(
                key not in condition_types or type(value) is not condition_types[key]
                for key, value in rule.eligibility_conditions.items()
            ):
                raise ValueError(
                    "Unknown or invalid eligibility condition; add reviewed engine support first."
                )
            if (
                rule.source_id not in sources
                or rule.official_source_url != sources[rule.source_id].url
            ):
                raise ValueError("Rule source mismatch.")
            if rule.effective_to and rule.effective_to < rule.effective_from:
                raise ValueError("Invalid effective interval.")
            for other in self.rules:
                if (
                    rule.id != other.id
                    and set(rule.payment_methods) & set(other.payment_methods)
                    and rule.failure_scenario == other.failure_scenario
                ):
                    if rule.effective_from <= (
                        other.effective_to or date.max
                    ) and other.effective_from <= (rule.effective_to or date.max):
                        raise ValueError("Overlapping rules for the same scenario.")
        return self


def load_catalog() -> RuleCatalog:
    return RuleCatalog.model_validate_json(
        (Path(__file__).resolve().parents[1] / "regulations" / "rules.json").read_text(
            encoding="utf-8"
        )
    )


class RegulatoryEngine:
    def __init__(
        self, catalog: RuleCatalog | None = None, clock: DemoClock | None = None
    ):
        self.catalog = catalog or load_catalog()
        self.clock = clock or DemoClock()

    def source(self, identity: str) -> RuleSource:
        source = next((s for s in self.catalog.sources if s.id == identity), None)
        if source is None:
            raise DomainError("not_found", "Regulatory source not found.", 404)
        return source.model_copy(deep=True)

    def evaluate(self, request: EvaluationInput) -> EvaluationResult:
        day = request.transaction_date or request.transaction_at.astimezone(IST).date()
        as_of = request.as_of or self.clock.today
        resolved = (
            request.resolved_at.astimezone(IST).date() if request.resolved_at else None
        )
        if day > as_of or (resolved and (resolved < day or resolved > as_of)):
            raise DomainError(
                "invalid_regulatory_dates",
                "Transaction and resolution dates must be chronological and not after as_of.",
                422,
            )
        base = dict(
            transaction_date=day,
            as_of=as_of,
            timezone=self.catalog.timezone,
            principal_paise=request.debited_paise,
            catalog_version=self.catalog.catalog_version,
            explanation=[],
            caveats=[
                "Educational simulation; estimates are not guaranteed payments or legal determinations.",
                "Principal reversal and regulatory compensation are separate.",
                "Beneficiary/originator entitlement and bank evidence require review; this model does not select the compensation recipient.",
            ],
        )

        def result(status, reason, **extra):
            return EvaluationResult(
                eligibility=status, reason=reason, **{**base, **extra}
            )

        if request.debited_paise == 0:
            return result(
                "ineligible",
                "No account debit: the supported failed-debit rules do not apply.",
            )
        if (
            request.payment_status == "succeeded"
            or request.facts.failure_scenario == "ordinary_merchant_refund"
        ):
            return result(
                "ineligible",
                "Successful payments and ordinary merchant refunds are outside these failed-payment rules.",
            )
        if request.payment_status != "failed":
            return result(
                "manual_review", "The payment failure has not been established."
            )
        if request.facts.domestic is False or request.facts.customer_fault is True:
            return result(
                "ineligible",
                "The supported framework requires a domestic failure not attributable to the customer.",
            )
        if (
            request.facts.domestic is None
            or request.facts.customer_fault is None
            or request.facts.failure_scenario == "unknown"
        ):
            return result(
                "manual_review",
                "Confirm the precise failure, domestic scope and customer-fault facts. A generic failed-debit status is insufficient.",
            )
        matches = [
            r
            for r in self.catalog.rules
            if request.payment_method in r.payment_methods
            and request.facts.failure_scenario == r.failure_scenario
            and r.effective_from <= day
            and (r.effective_to is None or day <= r.effective_to)
        ]
        if not matches:
            return result(
                "unsupported",
                "No verified rule covers this method, failure scenario and transaction date.",
            )
        rule = matches[0]
        source = self.source(rule.source_id)
        observed_conditions = {
            "domestic": request.facts.domestic,
            "customer_fault": request.facts.customer_fault,
            "payment_status": request.payment_status,
            "account_debited": request.debited_paise > 0,
        }
        if any(
            observed_conditions[key] != value
            for key, value in rule.eligibility_conditions.items()
        ):
            return result(
                "ineligible",
                "The declared facts do not satisfy the configured rule conditions.",
                rule=rule,
                source=source,
            )
        if day > rule.verified_on:
            return result(
                "manual_review",
                "Transaction date is beyond the verified regulatory-source horizon.",
                rule=rule,
                source=source,
            )
        deadline = day + timedelta(days=rule.deadline_calendar_days)
        base.update(rule=rule, source=source, reversal_deadline=deadline)
        if (
            request.debited_paise != request.amount_paise
            or request.resolution_status in {"partial", "unknown"}
        ):
            return result(
                "manual_review",
                "Partial or uncertain reversal/debit evidence: compensation is withheld rather than inventing partial-refund treatment.",
            )
        if day > rule.verified_on or ((resolved or as_of) > rule.verified_on):
            return result(
                "manual_review",
                "The calculation extends beyond the verified-source horizon; reverify amendments before estimating accrual.",
            )
        end = resolved or as_of
        overdue = max(0, (end - deadline).days)
        compensation = overdue * rule.compensation_rate_paise_per_day
        explanation = [
            f"T is {day.isoformat()} in {self.catalog.timezone}; add {rule.deadline_calendar_days} calendar days (weekends/holidays included).",
            f"Reversal deadline: {deadline.isoformat()}. Evaluation ends on {(resolved or as_of).isoformat()}{' because a full reversal is recorded' if resolved else ' using the selected as_of date'}.",
            f"Overdue days = max(0, end date - deadline) = {overdue}; no charge on the deadline date.",
            f"Estimated compensation = {overdue} x {rule.compensation_rate_paise_per_day} paise = {compensation} paise.",
        ]
        return result(
            "supported",
            "Facts match a verified failed-payment entry, subject to evidence and regulated-entity review.",
            resolved_date=resolved,
            overdue_calendar_days=overdue,
            estimated_compensation_paise=compensation,
            final_estimated_compensation_paise=compensation if resolved else None,
            accrual_stopped=resolved is not None,
            explanation=explanation,
        )

    def escalation(self, request: EscalationInput) -> EscalationResult:
        policy = self.catalog.escalation
        source = self.source(policy.source_id)
        as_of = request.as_of or self.clock.today
        common = dict(as_of=as_of, source=source)

        def output(status, *explanations, **dates):
            return EscalationResult(
                status=status,
                explanation=list(explanations)
                + [
                    "This checks selected timing facts only; all Scheme maintainability conditions and entity coverage require review."
                ],
                **common,
                **dates,
            )

        if as_of < policy.effective_from or (
            request.existing_ombudsman_complaint_on
            and request.existing_ombudsman_complaint_on < policy.effective_from
        ):
            return output(
                "outside_supported_scheme",
                "Earlier proceedings may remain under the 2021 Scheme; this calculator supports the 2026 Scheme only.",
            )
        if as_of > source.verified_on:
            return output(
                "manual_review",
                "Reverify current Scheme guidance for dates beyond the source-verification horizon.",
            )
        received = request.complaint_received_on
        for value in [
            received,
            request.reply_received_on,
            request.last_communication_on,
            request.existing_ombudsman_complaint_on,
        ]:
            if value and value > as_of:
                raise DomainError(
                    "invalid_escalation_dates",
                    "Complaint/communication dates cannot be after as_of.",
                    422,
                )
        if not received:
            return output(
                "contact_entity_first",
                "First complain to the concerned regulated entity and retain dated proof of receipt.",
            )
        if any(
            value and value < received
            for value in [request.reply_received_on, request.last_communication_on]
        ):
            raise DomainError(
                "invalid_escalation_dates",
                "Replies and later communications cannot predate the complaint receipt.",
                422,
            )
        if (
            not request.reply_received_on
            and request.dissatisfied_with_reply is not None
        ):
            raise DomainError(
                "invalid_reply_facts",
                "A reply satisfaction answer requires a reply date.",
                422,
            )
        if request.entity_covered is False:
            return output(
                "manual_review",
                "The entity is reported outside RB-IOS coverage; check other RBI grievance channels such as CEPC where applicable.",
            )
        if request.written_complaint_and_proof is not True:
            return output(
                "manual_review", "A prior complaint with proof must be established."
            )
        if (
            request.response_period_checked is not True
            or request.applicable_response_days is None
        ):
            return output(
                "manual_review",
                "Confirm the response period prescribed by RBI/NPCI/card-network guidance; do not assume 30 days when a longer period applies.",
            )
        deadline = received + timedelta(
            days=max(policy.minimum_response_days, request.applicable_response_days)
        )
        last = max(
            d
            for d in [
                request.reply_received_on,
                request.last_communication_on,
                deadline,
            ]
            if d is not None
        )
        filing = last + timedelta(days=policy.filing_window_days)
        dates = dict(response_deadline=deadline, filing_deadline=filing)
        if request.reply_received_on and request.dissatisfied_with_reply is False:
            return output(
                "satisfied",
                "A satisfactory reply is reported; no dissatisfaction route is inferred.",
                **dates,
            )
        if request.reply_received_on and request.dissatisfied_with_reply is None:
            return output(
                "manual_review",
                "Confirm whether the received reply/resolution is unsatisfactory.",
                **dates,
            )
        if (
            request.entity_covered is not True
            or request.parallel_adjudication is not False
            or request.other_maintainability_confirmed is not True
        ):
            return output(
                "manual_review",
                "Coverage, parallel adjudication, limitation and other maintainability facts are incomplete or require review. Criminal proceedings alone are not treated as the same excluded grievance.",
                **dates,
            )
        if as_of > filing:
            return output(
                "timing_window_expired_manual_review",
                "The modelled 90-day filing window has passed; obtain case-specific guidance rather than assuming acceptance.",
                **dates,
            )
        if not request.reply_received_on and as_of <= deadline:
            return output(
                "waiting_period",
                "The applicable response period has not fully expired. A dissatisfied reply may permit earlier escalation.",
                **dates,
            )
        return output(
            "timing_window_open_manual_review",
            "The supplied timing facts fall within the modelled window. No automatic eligibility or submission is performed.",
            **dates,
        )


class RegulatoryService:
    def __init__(self, ledger: LedgerService, engine: RegulatoryEngine | None = None):
        self.ledger = ledger
        self.engine = engine or RegulatoryEngine(clock=ledger.clock)

    def evaluate_transaction(
        self, identity: str, as_of: date | None = None
    ) -> EvaluationResult:
        return self.evaluate_view(self.ledger.transaction(identity), as_of)

    def evaluate_view(self, t, as_of: date | None = None) -> EvaluationResult:
        observed = as_of or self.engine.clock.today
        completed = [
            r
            for r in t.refunds
            if r.status == RefundStatus.COMPLETED
            and r.completed_at
            and r.completed_at.astimezone(IST).date() <= observed
        ]
        partial = any(r.amount_paise != t.debited_paise for r in completed)
        full = next((r for r in completed if r.amount_paise == t.debited_paise), None)
        return self.engine.evaluate(
            EvaluationInput(
                payment_method=t.method,
                payment_status=t.payment_status,
                amount_paise=t.amount_paise,
                debited_paise=t.debited_paise,
                transaction_date=t.date,
                facts=t.failure_context or FailureContext(),
                as_of=observed,
                resolution_status="partial"
                if partial
                else "full_reversal"
                if full
                else "unresolved",
                resolved_at=full.completed_at if full and not partial else None,
            )
        )

    def complaint(self, identity: str, as_of: date | None = None) -> ComplaintDraft:
        # A deep-copied transaction aggregate keeps facts/evaluation at the same revision.
        tx = self.ledger.transaction(identity)
        evaluation = self.evaluate_view(tx, as_of)
        amount = lambda paise: f"INR {paise // 100}.{paise % 100:02d}"
        failure = (
            tx.failure_context.failure_scenario.replace("_", " ")
            if tx.failure_context
            else "precise failure not confirmed"
        )
        refund_status = (
            ", ".join(
                f"{r.reference}: {r.status} ({amount(r.amount_paise)})"
                for r in tx.refunds
            )
            or "No refund recorded"
        )
        lines = [
            "EDUCATIONAL SYNTHETIC DRAFT - review and edit before any use. Not sent.",
            "",
            "To: Grievance Redressal Officer of the concerned regulated entity [verify entity details]",
            f"Subject: Review of synthetic transaction {tx.reference}",
            "",
            f"Transaction reference: {tx.reference}",
            f"Payment method: {tx.method}",
            f"Merchant / beneficiary label: {tx.merchant}",
            f"Amount: {amount(tx.amount_paise)}; account debit: {amount(tx.debited_paise)}",
            f"Transaction date (India): {tx.date}",
            f"Payment status: {tx.payment_status}",
            f"Failure description: {failure}",
            f"Refund status: {refund_status}",
            "",
            f"Assessment: {evaluation.eligibility}. {evaluation.reason}",
        ]
        if evaluation.rule:
            lines += [
                f"Regulatory reference: {evaluation.rule.circular_reference}, entry {evaluation.rule.locator}.",
                f"Official source: {evaluation.rule.official_source_url}",
                f"Modelled reversal deadline: {evaluation.reversal_deadline}",
            ]
        else:
            lines += [
                "No specific compensation entitlement is asserted because a supported rule has not been established."
            ]
        if evaluation.estimated_compensation_paise is not None:
            lines += [
                f"Educational compensation estimate as of {evaluation.as_of}: {amount(evaluation.estimated_compensation_paise)}. This is separate from principal and is not a guaranteed payment."
            ]
        lines += [
            "",
            "Requested resolution: Please investigate the stated facts, confirm the debit/reversal evidence and arrange any outstanding reversal. Please assess and credit compensation only where applicable under verified RBI instructions, and provide a reasoned written response.",
            "",
            "Attachments to verify: synthetic transaction record, debit/reversal evidence and prior complaint acknowledgement.",
            "Complainant: [enter synthetic name and contact details for this demonstration]",
            "No complaint has been sent and no bank has been contacted.",
        ]
        return ComplaintDraft(
            transaction_id=identity,
            text="\n".join(lines),
            evaluation=evaluation,
            generated_for_date=evaluation.as_of,
        )
