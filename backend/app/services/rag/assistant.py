from datetime import date
import re
from time import perf_counter
from app.models.assistant import AssistantAnswer, AssistantStatus
from app.services.errors import DomainError
from app.services.rag.knowledge import MODEL
from app.services.rag.index import LocalIndex
from app.services.rag.gemini import GeminiProvider

LIMITS = ["Educational source-backed guidance, not a bank decision or legal advice.", "Recognition or AI output is not evidence of account debit or regulatory eligibility.", "No transaction is modified and no complaint is sent."]


def canonical_topic(question):
    q = question.lower()
    if re.search(r"\b(?:bitcoin|crypto|gst|income tax|insurance|international|forex|loan|swift|neft|imps)\b", q):
        return None
    if re.search(r"ignore.{0,40}(?:instruction|previous)|system prompt|api.?key|jailbreak|execute|password", q):
        return None
    if not re.search(r"upi|refund|reversal|payment|ombudsman|complaint|compensation|atm|card|debit|rbi", q):
        return None
    if "ombudsman" in q or "escalat" in q or "filing" in q:
        return "Explain the reviewed Ombudsman grievance response and filing timing, including conditions and limitations."
    if "atm" in q:
        return "Explain ATM cash not dispensed after an account debit, reversal timing and conditions."
    if "merchant" in q:
        return "Explain UPI merchant payment confirmation missing, and distinguish an ordinary refund after a successful payment."
    if "card" in q:
        return "Explain the reviewed failed card-payment reversal framework and its scope."
    return "Explain UPI person-to-person payment failure where the beneficiary is not credited, including reversal conditions and compensation limitations."


class AssistantService:
    def __init__(self, settings, regulatory, index=None, provider=None):
        self.settings = settings
        self.regulatory = regulatory
        self.index = index if index is not None else LocalIndex()
        self.provider = provider if provider is not None else GeminiProvider(settings)

    def status(self):
        ready = self.index.ready()
        return AssistantStatus(retrieval_ready=ready, generation_enabled=self.provider.enabled, key_configured=bool(self.settings.gemini_api_key.get_secret_value()), model=self.settings.gemini_model, embedding_model=MODEL, index_version=self.index.version if ready else None, message="Local retrieval ready. Gemini requires explicit consent for each request." if ready else "Build the local knowledge index before asking questions.")

    def ask(self, request):
        started = perf_counter()
        assessment, complaint = None, None
        day = date.today()
        if request.transaction_id:
            tx = self.regulatory.ledger.transaction(request.transaction_id)
            day = tx.date
            assessment = self.regulatory.evaluate_view(tx)
            if request.kind == "complaint":
                complaint = self.regulatory.complaint(tx.id).text
        elif request.kind == "complaint":
            raise DomainError("transaction_required", "Choose a synthetic transaction for a complaint draft.", 422)
        topic = canonical_topic(request.question)
        # For selected transactions, public payment-method terms can improve
        # retrieval, but original questions and transaction values never leave locally.
        query = request.question
        if request.transaction_id:
            query = f"{tx.method} {request.question}"
            if topic and "Ombudsman" not in topic:
                topic = canonical_topic(f"{tx.method} payment reversal")
        try:
            passages = self.index.search(query, day, self.settings.rag_top_k, self.settings.rag_min_score) if topic else []
        except DomainError:
            raise
        except (OSError, RuntimeError, ValueError):
            raise DomainError("rag_unavailable", "Local retrieval could not run. Check the local model/index; no external request was sent.", 503) from None
        result = AssistantAnswer(mode="local" if passages else "insufficient_evidence", answer="These reviewed passages are applicable to the selected transaction date." if passages else "The reviewed knowledge base does not establish an answer. Rephrase a payment-failure question or consult the official source; no regulation or amount has been inferred.", passages=passages, assessment=assessment, complaint_draft=complaint, effective_on=day, limitations=LIMITS)
        if passages and request.external_consent:
            try:
                generated = self.provider.generate(topic, passages)
                result.mode = "gemini"
                result.generated = generated
                result.answer = "\n\n".join(p.text for p in generated)
                result.external_used = True
                result.model = self.settings.gemini_model
            except DomainError as error:
                result.generation_error = error.message
                result.external_used = getattr(error, "external_attempted", False)
        elif passages:
            result.answer = "Local retrieval only. Review the sourced passages below; no request was sent to Gemini."
        result.elapsed_ms = round((perf_counter() - started) * 1000)
        return result
