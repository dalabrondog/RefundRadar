# Phase 4: RBI regulatory rule engine

Implemented and verified 26 December 2026. Educational local simulation only: no legal determination, guaranteed compensation, bank communication or real funds movement. Stop after Phase 4.

## Official research and version selection

| Source | Applicability used | Verified sections |
| --- | --- | --- |
| [RBI/2019-20/67, 20 September 2019](https://rbi.org.in/scripts/NotificationUser.aspx?Id=11693) | Effective 15 October 2019; historical version through 23 December 2026 | Annex general instructions and rows 1(a), 2(a–c), 4(a–b) |
| [Digital Payments – Customer Protection Directions, 2026](https://rbi.org.in/scripts/NotificationUser.aspx?Id=13807&Mode=0) | Issued/effective 24 December 2026; RBI/DPSS/2026-27/484 | Sections 1.1, 3.2, 4.3–4.9; Table 1; sections 8–8.3 repeal/savings |
| [Integrated Ombudsman Scheme 2026 official FAQ](https://www.rbi.org.in/Scripts/FAQView.aspx?Id=153) | Effective 1 July 2026 for new proceedings | FAQ 1, 13, 16–18, including clause 10 timing guidance |

The December 2026 consolidation supersedes the 2019 circular and retains the selected TAT/rate entries. Transaction date selects the catalog version. This is a deterministic implementation policy, not a legal interpretation of every transitional case. Existing/saved proceedings and unusual transitional cases require review. The demo clock remains 20 December 2026, so default examples correctly select the historical source. The standalone calculator can assess transactions on 24–26 December using the consolidated source.

Research covered official references, relevant selected rows and a scoped amendment search. It is not an exhaustive legal audit. The linked Scheme PDF returned an access/challenge response to the research tool; the readable official FAQ supplies the implemented guidance. No PDF was archived or claimed as read. Metadata and paraphrased source notes are in [regulatory/README.md](regulatory/README.md), prepared for future retrieval work without implementing RAG.

## Supported failures

All require a domestic failure not attributable to the customer, failed payment evidence and an account debit. Unknown facts require manual review. The model does not decide which party is entitled to compensation: credit-push failures can involve originator or beneficiary circumstances.

| Method | Explicit failure | Deadline | Rate beyond deadline |
| --- | --- | --- | --- |
| UPI P2P | Debited; beneficiary not credited | T+1 calendar day | 10000 paise/day (₹100) |
| UPI merchant | Debited; merchant confirmation missing | T+5 calendar days | 10000 paise/day |
| ATM | Debited; cash not dispensed | T+5 calendar days | 10000 paise/day |
| Card transfer | Debited; beneficiary card not credited | T+1 calendar day | 10000 paise/day |
| Debit/credit card merchant | Debited; merchant confirmation missing, including supported PoS/CNP entry | T+5 calendar days | 10000 paise/day |

Successful payments, ordinary merchant refunds and failures without account debit are ineligible under these selected failed-debit rules. Unmatched methods/scenarios/effective dates return `unsupported`. Missing facts, uncertain resolution, partial debit or any partial-refund component return `manual_review`. Monetary outputs are null, displayed as **Not estimated**, rather than an invented zero. A supported on-time failure legitimately has zero accrued compensation.

## Algorithm and configuration

`backend/app/regulations/rules.json` contains ten entries (five failure patterns × two date versions), source records and escalation policy. Each rule includes ID, methods, failure scenario, eligibility conditions, effective interval, calendar-day TAT, integer-paise daily rate, official URL/reference/locator and verification date.

The catalog validates schema/timezone, IDs, source references, intervals, condition keys/types and overlapping coverage. Supported condition keys are domestic, customer_fault, payment_status and account_debited. Their configured values are checked against evidence. Rates, deadlines, effective intervals and methods come from configuration; genuinely new evidence types require reviewed code support. Do not treat adding an unreviewed source as a valid regulatory update.

1. Validate strict integer amounts, offset-aware timestamps, chronological dates and exactly one transaction date/timestamp.
2. Convert timestamps to India calendar dates (UTC+05:30). Select the matching method/scenario/date rule and verify evidence.
3. `deadline = transaction India date + deadline_calendar_days`. T is the transaction calendar date; weekends and holidays count.
4. `end = full reversal India date`, when fully resolved; otherwise selected `as_of` (default demo date).
5. `overdue_days = max(0, end - deadline)` in whole calendar days. No compensation on the deadline date.
6. `estimated_compensation_paise = overdue_days × configured daily paise`. Never use floating-point money.
7. A single full reversal freezes the modelled amount and exposes `accrual_stopped` and `final_estimated_compensation_paise`. It is not an award or confirmed compensation payment. Principal remains separate.

Partial refunds, including eventual full recovery through multiple partial components, are intentionally withheld for manual review; no pro-rata treatment is invented. Full reversal is a synthetic proxy for funds received at the appropriate issuer/originator. Real evidence is unavailable in this prototype. Evaluations extending beyond the verified-source horizon require re-verification rather than extrapolation. IST fixed offset is appropriate for supported post-2019 dates and avoids a Windows timezone database dependency.

Regulatory reads operate on one copied ledger aggregate, preserving an internally consistent refund/event view. They do not change reservations, receipts or balances. Existing atomic repository lifecycle operations are retained. Use one Uvicorn worker. Restart/reload resets synthetic memory.

## Worked examples

| Scenario | Calculation | Result |
| --- | --- | --- |
| UPI P2P debit ₹1000 on 18 Dec; unresolved as of 20 Dec | Deadline 19 Dec; 1 late day × ₹100 | ₹100 estimated; principal ₹1000 separate |
| Same failure fully reversed 20 Dec; assessed 21 Dec | End remains 20 Dec | ₹100 final modelled amount; accrual stopped |
| UPI merchant debit 15 Dec, assessed 20 Dec | T+5 = 20 Dec | 0 overdue days; ₹0 accrued |
| ATM debit 15 Dec, assessed 22 Dec | Deadline 20 Dec; 2 late days | ₹200 estimated |
| UPI debit with partial recovery | Treatment not established | Manual review; no monetary estimate |
| Successful merchant payment awaiting refund | Not a qualifying failed-payment pattern | Ineligible; no monetary estimate |

## REST API

All endpoints below start with `/api/v1/regulatory`. Swagger is at http://localhost:8000/docs. Response models and error envelopes follow the existing FastAPI contracts.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/rules` | Versioned rule records |
| GET | `/sources` | Source metadata |
| GET | `/sources/{source_id}` | One source; unknown ID gives 404 |
| POST | `/evaluate` | Standalone eligibility, deadline and compensation |
| POST | `/compensation` | Same deterministic calculation contract |
| GET | `/transactions/{transaction_id}/evaluation?as_of=YYYY-MM-DD` | Assess a backend-owned synthetic transaction |
| POST | `/transactions/{transaction_id}/complaint-draft` | Draft text; body `{}` or `{ "as_of": "2026-12-20" }` |
| POST | `/escalation` | Selected Ombudsman timing facts and review guidance |

Example calculation body:

```json
{
  "payment_method": "UPI P2P",
  "payment_status": "failed",
  "amount_paise": 100000,
  "debited_paise": 100000,
  "transaction_date": "2026-12-18",
  "as_of": "2026-12-20",
  "facts": {
    "failure_scenario": "beneficiary_not_credited",
    "domestic": true,
    "customer_fault": false
  },
  "resolution_status": "unresolved"
}
```

For full reversal use `resolution_status: "full_reversal"` and `resolved_at`, for example `2026-12-20T12:00:00+05:30`. Instead of transaction_date, callers may supply an offset-aware transaction_at. Invalid bodies/chronology yield 422, unknown transaction/source 404. Pure-read POSTs need no mutation operation ID. No endpoint sends complaints or calls RBI/banks.

## Complaints and escalation

Deterministic drafts include reference, method, original amount/date, declared failure, refund state, applicable source, conditional estimate and requested resolution. Unsupported cases state why no estimate is supplied. The frontend supports editing (including clearing), copy and local text download. Draft generation is read-only; `sent` is always false. Users must review the text and manually choose any subsequent destination.

The 2026 FAQ changes the older commonly quoted timing rules. A prior entity complaint and proof are required. The response period is at least 30 days, or a higher applicable RBI/NPCI/card-network period that the user has checked. A dissatisfied response can permit earlier escalation. The filing window is 90 days from the later of the applicable response-period expiry and last communication. The model treats the response-deadline date as still waiting absent a dissatisfied reply; filing is inclusive through the calculated final date.

Coverage, maintainability, parallel proceedings, limitation, saved earlier proceedings and higher response periods require declarations/review. Police/criminal action alone is not automatically treated as the excluded parallel grievance proceeding. Missing declarations produce manual review. The endpoint never declares automatic eligibility, files a complaint, predicts an award or decides limitation condonation. CMS is a manual official link only.

## Frontend architecture and use

- Failed-debit creation optionally captures precise failure, domestic scope and customer fault; defaults remain unknown.
- Transaction details show sourced assessment, editable assessment date, explanation and complaint controls.
- Refund Tracker includes an expandable standalone calculator and source/rule register.
- Disputes includes an expandable escalation timing form.
- Typed contracts/services call the existing shared `src/lib/api.ts`; all financial decisions remain in FastAPI. No production fixture/fake-success fallback.
- Existing pine/jade palette, typography, native dialogs, routing, health check and Vite React deduplication are preserved. Simulator estimates remain visibly separate from RBI dates.

## File inventory and dependencies

New backend files: `app/regulations/rules.json`, `app/models/regulatory.py`, `app/services/regulatory.py`, `app/api/v1/regulatory.py`, `tests/test_regulatory.py`.

New frontend files: `src/models/regulatory.ts`, `src/services/regulatory.ts`, `src/utils/regulatory.ts`, `src/components/RegulatoryResult.tsx`, `RegulatoryAssessment.tsx`, `RegulatoryCalculator.tsx`, `EscalationAssessment.tsx`, `src/regulatory.test.tsx`, `src/test/fixtures/regulatory.json` (test-only).

Modified existing code: backend main, system info/model and tests, ledger schemas/service; frontend transaction model/service, new-transaction and detail components, Refunds/Disputes pages and shared CSS. Documentation includes this file, regulatory metadata/notes, root README/PROJECT/ARCHITECTURE/ROADMAP/AGENTS, DESIGN, frontend README and verification/command records.

No new runtime or test dependencies were required; existing FastAPI/Pydantic/Uvicorn/Pytest and React/TypeScript/Vite/Vitest/Testing Library are reused. Ruff was run through the existing uv tool workflow for static checks/formatting; it is not an application dependency. Dependency lockfiles are unchanged. No cloud/AI/OCR/payment integration, billing, public deployment or Git commit/push.

## Verification

Final command results are recorded in [PHASE4-VERIFICATION.md](PHASE4-VERIFICATION.md). Backend tests cover all supported methods and versions, before/on/after boundaries, full early/late reversal, integer amounts, no debit/successful/unknown/partial cases, timezone/year boundaries, catalog validation, HTTP errors, drafts, escalation dates/unknown facts and ledger non-mutation. Previous endpoint, concurrency, reservation and idempotency tests remain included. Frontend tests cover calculator/result/service interactions, draft editing/copy/download, unknown evidence, escalation and existing workflows; jsdom is not visual verification.

Actual desktop Chrome verification on 26 December:

1. Created `RBI-CHROME-1226`, synthetic UPI P2P failed debit ₹1000, dated 18 December, beneficiary uncredited, domestic yes/customer fault no.
2. Detail view rendered deadline 19 December, 1 overdue day, ₹100 estimate as of demo 20 December and linked official historical source.
3. Generated and inspected the editable complaint draft containing the correct reference, facts, amount and regulatory source.
4. Initiated a full ₹1000 refund, started processing and completed it using UI controls. Payment remained failed; refund became completed; recovery/event history updated.
5. Moved assessment date to 21 December. Final modelled compensation stayed ₹100; accrual stopped on 20 December.
6. Opened successful `RR-DEMO-102410` (DMart). It showed ineligible and **Not estimated**, with no fabricated compensation.

These checks establish the requested desktop workflow. They do not establish exhaustive mobile, screen-reader, visual regression or every-route browser coverage. Copy/download and escalation edge cases have automated interaction coverage. In-memory records may reset during subsequent Python reload. Recreate the same scenario with the above facts if needed.
