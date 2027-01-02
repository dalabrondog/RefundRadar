"""Reproducible paraphrases of the reviewed Phase 4 catalog, not full RBI PDFs."""
from datetime import date, timedelta
import hashlib
import json
from app.models.assistant import Passage
from app.services.regulatory import load_catalog
from app.services.errors import DomainError

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
DIMENSIONS = 384
PIPELINE_VERSION = "rag-v2-onnx-quint8-avx2-mean256"


def chunk(text: str, limit=650, overlap=80):
    if not 0 <= overlap < limit:
        raise ValueError("Invalid chunk overlap")
    words = text.split()
    parts, current = [], ""
    for word in words:
        if current and len(current) + len(word) + 1 > limit:
            parts.append(current)
            current = current[-overlap:].split(" ", 1)[-1] if overlap else ""
        current = (current + " " + word).strip()
    if current:
        parts.append(current)
    return parts


def corpus(catalog=None):
    catalog = catalog or load_catalog()
    sources = {s.id: s for s in catalog.sources}
    result = []
    for rule in catalog.rules:
        source = sources.get(rule.source_id)
        if source is None or not source.locators or source.url != rule.official_source_url:
            raise DomainError("rag_sources", "Reviewed source metadata is missing or inconsistent.", 503)
        if not source.url.startswith(("https://rbi.org.in/", "https://www.rbi.org.in/")):
            raise DomainError("rag_sources", "Only the reviewed official RBI sources are allowed.", 503)
        text = (
            f"{' and '.join(rule.payment_methods)}: {rule.failure_scenario.replace('_', ' ')}. "
            f"For domestic failed payments where the account was debited and the failure was not caused by the customer, "
            f"the selected framework provides reversal by T+{rule.deadline_calendar_days} calendar days. "
            f"T is the transaction date; weekends and holidays count. The modelled rate beyond that deadline is INR {rule.compensation_rate_paise_per_day // 100} per calendar day. "
            "Principal reversal is separate from compensation. Partial evidence, partial reversals and recipient entitlement require review. "
            "A successful merchant payment awaiting an ordinary refund is not automatically this failed-payment case. "
            f"This version applies from {rule.effective_from} through {rule.effective_to or 'the current reviewed interval'}. "
            f"{source.notes}"
        )
        for i, part in enumerate(chunk(text)):
            result.append(Passage(id=f"{rule.id}-{i}", text=part, source_id=source.id, title=source.title, url=source.url, reference=source.reference, section=rule.locator, effective_from=rule.effective_from, effective_to=rule.effective_to, verified_on=rule.verified_on))
    source = sources[catalog.escalation.source_id]
    text = (
        "Ombudsman grievance escalation timing is separate from payment reversal and compensation. "
        "A prior complaint to the regulated entity with proof is required. Check the applicable response period: "
        f"the selected policy uses at least {catalog.escalation.minimum_response_days} days and a {catalog.escalation.filing_window_days}-day filing window, but longer response periods and the last communication must be checked. "
        "An unsatisfactory reply can change the timing path. Coverage, parallel proceedings, limitation, saved earlier proceedings and maintainability require human review. "
        "The application never files a complaint or predicts an award. " + source.notes
    )
    for i, part in enumerate(chunk(text)):
        result.append(Passage(id=f"{source.id}-{i}", text=part, source_id=source.id, title=source.title, url=source.url, reference=source.reference, section="FAQ 13, 16-18; Scheme clause 10", effective_from=source.effective_from, effective_to=source.effective_to, verified_on=source.verified_on))
    return result


def fingerprint(passages):
    body = {"pipeline": PIPELINE_VERSION, "model": MODEL, "revision": REVISION, "passages": [p.model_dump(mode="json", exclude={"score"}) for p in passages]}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def applicable(passage, day, verified_today=None):
    today = verified_today or date.today()
    return passage.effective_from <= day and (passage.effective_to is None or day <= passage.effective_to) and today - timedelta(days=90) <= passage.verified_on <= today
