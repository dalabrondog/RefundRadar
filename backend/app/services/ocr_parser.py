"""Conservative labelled-text parsing. Recognition scores are not factual certainty."""
from datetime import datetime
import re
from app.models.ocr import OCRFields, ExtractedField, OCRLine


def paise(value: str) -> int | None:
    if not re.fullmatch(r"(?:\d+|\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})*,\d{3})(?:\.\d{1,2})?", value):
        return None
    whole, _, fraction = value.replace(",", "").partition(".")
    amount = int(whole) * 100 + int(fraction.ljust(2, "0") or "0")
    return amount if 1 <= amount <= 1_000_000_000 else None


def candidate(items: list[tuple[str | int, float]], note="Recognized text only; review before use.") -> ExtractedField:
    scores = {}
    for value, score in items:
        scores[value] = max(scores.get(value, 0), score)
    if not scores:
        return ExtractedField()
    values = list(scores)
    if len(values) > 1:
        return ExtractedField(state="ambiguous", candidates=values, confidence=min(scores.values()), note="Conflicting or ambiguous values. Choose the correct value manually.")
    value = values[0]
    return ExtractedField(value=value, candidates=values, confidence=scores[value], state="present" if scores[value] >= 75 else "low_confidence", note=note)


def dates(text: str) -> list[str]:
    result = []
    for match in re.finditer(r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}[/-]\d{1,2}[/-]\d{4}\b|\b\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4}\b", text):
        value = match.group()
        formats = ["%Y-%m-%d"] if re.match(r"\d{4}-", value) else ["%d %b %Y", "%d %B %Y"] if re.search("[A-Za-z]", value) else ["%d/%m/%Y", "%m/%d/%Y"]
        for fmt in formats:
            try:
                result.append(datetime.strptime(value.replace("-", "/") if "/" in fmt else value, fmt).date().isoformat())
            except ValueError:
                pass
    return list(dict.fromkeys(result))


def extract_fields(lines: list[OCRLine]) -> OCRFields:
    found = {key: [] for key in OCRFields.model_fields}
    for line in lines:
        text, score = line.text.strip(), line.confidence
        def add(key, value):
            if value is not None:
                found[key].append((value, score))
        for currency, pattern in [("INR", r"\bINR\b|₹|\bRs\.?\b"), ("USD", r"\bUSD\b|\$"), ("EUR", r"\bEUR\b|€")]:
            if re.search(pattern, text, re.I):
                add("currency", currency)
        match = re.match(r"(?:transaction amount|payment amount|amount|total|paid)\s*[:\-]?\s*(?:INR|Rs\.?|₹)?\s*([+-]?[\d,]+(?:\.\d+)?)\b", text, re.I)
        if match:
            add("amount_paise", paise(match[1]))
        match = re.match(r"(?:transaction reference|transaction id|UPI ref(?:erence)?|reference|UTR|RRN)\s*[:#\-]?\s*([A-Z0-9][A-Z0-9-]{5,39})\b", text, re.I)
        if match:
            add("reference", match[1])
        match = re.match(r"(?:merchant|recipient|paid to|to)\s*:\s*(.{2,80})$", text, re.I)
        if match:
            add("merchant", match[1].strip())
        if re.match(r"(?:date|transaction date|paid on|time|transaction time)\b", text, re.I):
            for value in dates(text):
                add("date", value)
            for match in re.finditer(r"\b(\d{1,2}:\d{2}(?::\d{2})?)\s*(AM|PM)?\b", text, re.I):
                raw = match[1] + (" " + match[2].upper() if match[2] else "")
                fmt = ("%I:%M:%S" if match[1].count(":") == 2 else "%I:%M") + " %p" if match[2] else "%H:%M:%S" if match[1].count(":") == 2 else "%H:%M"
                try:
                    add("time", datetime.strptime(raw, fmt).strftime("%H:%M:%S"))
                except ValueError:
                    pass
        if re.match(r"(?:payment method|method|instrument)\s*:", text, re.I):
            value = text.split(":", 1)[1].strip()
            choices = [("UPI P2P", r"UPI\s*P2P"), ("UPI Merchant", r"UPI\s*Merchant"), ("Debit card", r"Debit\s*card"), ("Credit card", r"Credit\s*card"), ("ATM", r"\bATM\b"), ("Card transfer", r"Card\s*transfer")]
            matched = [name for name, pattern in choices if re.fullmatch(pattern, value, re.I)]
            for name in matched:
                add("method", name)
            if not matched and re.fullmatch("UPI|Card", value, re.I):
                for name in (["UPI P2P", "UPI Merchant"] if value.lower() == "upi" else ["Debit card", "Credit card"]):
                    add("method", name)
        match = re.match(r"(?:payment status|status|payment)\s*:?\s*(successful|success|succeeded|completed|failed|failure|pending)\b", text, re.I)
        if match:
            add("payment_status", "failed" if match[1].lower() in {"failed", "failure"} else "pending" if match[1].lower() == "pending" else "succeeded")
    fields = OCRFields(**{key: candidate(values) for key, values in found.items()})
    if found["amount_paise"] and (fields.currency.state == "ambiguous" or fields.currency.value != "INR"):
        fields.amount_paise = ExtractedField(state="ambiguous", note="Currency is unconfirmed or not INR. No conversion or INR amount is inferred.")
    return fields
