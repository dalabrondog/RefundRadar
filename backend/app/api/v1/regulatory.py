from datetime import date
from fastapi import APIRouter
from app.models.regulatory import (
    EvaluationInput,
    EvaluationResult,
    RegulatoryRule,
    RuleSource,
    DraftRequest,
    ComplaintDraft,
    EscalationInput,
    EscalationResult,
)
from app.models.ledger import ErrorResponse
from app.services.regulatory import RegulatoryService


def create_regulatory_router(service: RegulatoryService) -> APIRouter:
    router = APIRouter(
        prefix="/regulatory",
        tags=["educational regulatory rules"],
        responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
    )

    @router.get("/rules", response_model=list[RegulatoryRule])
    def rules():
        """Verified versioned entries, not a claim of exhaustive regulatory coverage."""
        return service.engine.catalog.rules

    @router.get("/sources", response_model=list[RuleSource])
    def sources():
        return service.engine.catalog.sources

    @router.get("/sources/{source_id}", response_model=RuleSource)
    def source(source_id: str):
        return service.engine.source(source_id)

    @router.post("/evaluate", response_model=EvaluationResult)
    def evaluate(request: EvaluationInput):
        """Standalone deterministic eligibility, deadline and compensation estimate. Pure read, no money movement."""
        return service.engine.evaluate(request)

    @router.post("/compensation", response_model=EvaluationResult)
    def compensation(request: EvaluationInput):
        return service.engine.evaluate(request)

    @router.get(
        "/transactions/{transaction_id}/evaluation", response_model=EvaluationResult
    )
    def transaction_evaluation(transaction_id: str, as_of: date | None = None):
        return service.evaluate_transaction(transaction_id, as_of)

    @router.post(
        "/transactions/{transaction_id}/complaint-draft", response_model=ComplaintDraft
    )
    def draft(transaction_id: str, request: DraftRequest):
        """Generate editable text only. Never sends or records an external complaint."""
        return service.complaint(transaction_id, request.as_of)

    @router.post("/escalation", response_model=EscalationResult)
    def escalation(request: EscalationInput):
        return service.engine.escalation(request)

    return router
