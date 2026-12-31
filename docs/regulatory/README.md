# Regulatory reference material

Verified 26 December 2026. `sources.json` records official URLs, references, dates, locators and the scoped verification statement. The executable rule catalog remains `backend/app/regulations/rules.json`; this documentation copy is not loaded at runtime. Regenerate this copy when changing verified sources.

These are paraphrased research notes and metadata, not a full document archive. The official RBI HTML circular, consolidated Directions and Ombudsman FAQ were consulted. The linked Scheme PDF could not be read through the research tool because of its access/challenge response; do not claim it was downloaded or parsed.

Phase 7 uses these reviewed source IDs/locators to generate explicitly labelled catalog paraphrases with local CPU embeddings and FAISS. It does not claim this directory contains full official documents. No runtime web fetching changes the reviewed source set. See ../AI-RAG.md for ingestion, temporal filtering and actual verification.

## Reference notes

- `rbi-tat-2019`: effective 15 October 2019; domestic failures not attributable to customer; T is calendar transaction date; selected T+1/T+5 entries and ₹100/day beyond deadline. Credit-push compensation recipient depends on circumstances; this application does not decide recipient entitlement.
- `rbi-customer-protection-2026`: effective 24 December 2026; consolidated selected customer-protection provisions, selected table entries retained, repeal/savings provisions supersede the historical circular. Transitional disputes require review.
- `rbi-ios-2026`: current FAQ effective 1 July 2026; prior complaint/proof, 30 days or applicable higher response period, dissatisfied-response path, 90-day filing window based on applicable deadline/last communication, and maintainability/coverage checks. Older saved proceedings are not automatically assessed under the new workflow.

Do not expand coverage from snippets or assumptions. Review the full relevant official provision and effective date, add tests and update verification metadata before changing executable rules.
