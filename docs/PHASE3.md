# Phase 3: backend simulation and refund lifecycle

FastAPI owns all transactions, refunds, disputes, events and dashboard calculations. Records are synthetic and remain in backend memory until reset or restart. Browser refresh preserves them. The displayed demo clock is fixed at 20 December 2026, regardless of the computer's current date. No Phase 4 work or external integrations were introduced.

## Architecture and accounting

Versioned routers call LedgerService, which uses a LedgerRepository protocol. The in-memory implementation provides a locked unit of work with rollback on failure. The lock protects balance checks, writes, event history and operation receipts together. Returned objects are deep copies. A future Firestore implementation must provide equivalent transactional guarantees; Firestore is not implemented.

Money uses integer paise throughout. Request amounts reject floats, booleans, numeric strings, nonpositive values and values above 1,000,000,000 paise. Decimal UI inputs are parsed with integer/BigInt operations; INR display avoids floating-point money arithmetic.

Payment, refund and dispute states are independent. A refund never changes a failed payment to a successful payment. Pending/processing refunds reserve money; completed refunds count toward recovered money; failed refunds release their reservation. Remaining refundable balance = debited paise - completed refunds - active reservations.

Every POST body includes a UUID operation_id. Identical retries return the original receipt without changing balances, events or revision. Reuse with a different operation/payload returns 409. Receipts survive explicit reset within the process so delayed retries do not repeat old mutations. Historical receipts may refer to pre-reset records, so clients refresh the current workspace after success. Receipts disappear on process restart.

Run one Uvicorn worker. The lock is process-local, not distributed. Aggregate copies and unbounded in-memory receipts suit a small local prototype, not production financial storage.

## Scenarios and state machines

Supported fictional methods: UPI P2P, UPI Merchant, Debit card, Credit card and ATM.

| Scenario | Payment status | Account debit | Initial refund |
| --- | --- | --- | --- |
| Successful payment | succeeded | full | none |
| Failed without debit | failed | zero | none |
| Failed with debit | failed | full | none; initiate from details |
| Refund pending | succeeded | full | full pending refund |
| Refund completed | succeeded | full | full completed refund |
| Partial refund | succeeded | full | half refunded, rounded down to whole paise |

The partial scenario requires at least two paise. Any eligible debit can receive partial refund requests up to its unreserved balance.

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> processing
    pending --> failed
    processing --> completed
    processing --> failed
    completed --> [*]
    failed --> [*]
```

Failed refunds can be replaced by a new refund record. Completed and failed records are terminal. Disputes allow open -> under_review/resolved/rejected and under_review -> resolved/rejected; resolved/rejected are terminal. A dispute requires an unrecovered debit and no existing active dispute. Resolving a dispute does not manufacture a refund.

Every state change appends a typed event with entity ID/type, prior/new status and timestamp. Scenarios starting with a completed refund still emit pending, processing and completed events. Original seed merchants, references and amounts are preserved. Former wallet/net-banking examples are mapped to supported fictional instruments.

New refund estimates are three calendar days from the fixed demo date. These are illustrative dates, not RBI rules. Historical sample estimates remain intact.

## API endpoints

All paths use /api/v1. Generated schemas and request bodies are at http://localhost:8000/docs.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /health, /info | System status; info now version 0.3.0, phase 3 |
| GET, POST | /transactions | Server queries or scenario creation (201) |
| GET | /transactions/{id} | Transaction, independent states, balances and history |
| GET | /transactions/{id}/events | Typed event history |
| GET | /transactions/export.csv | All matching records; ignores page limits |
| POST | /transactions/{id}/refunds | Reserve a full/partial refund (201) |
| GET | /refunds, /refunds/{id} | Refund list/detail |
| POST | /refunds/{id}/transitions | Valid lifecycle transition |
| POST | /transactions/{id}/disputes | Open an eligible simulated dispute (201) |
| GET | /disputes, /disputes/{id} | Dispute list/detail |
| POST | /disputes/{id}/transitions | Valid dispute transition |
| GET | /dashboard | Backend-calculated metrics and activity |
| GET | /workspace | Atomic cross-page snapshot and revision |
| POST | /demo/reset | Reset the shared synthetic dataset |

Transaction queries: search, status, payment_status, method, date_from, date_to, attention, sort, order, page, page_size. Sort keys: date, amount, reference, merchant, status and method. Page starts at 1; page size is 1-100. Status is an explicitly derived presentation summary; payment_status independently selects succeeded/failed. CSV uses the same filters, integer-derived decimal amounts and spreadsheet formula protection.

Errors consistently use `{error:{code,message,details}}`: validation 422, not found 404, duplicate/balance/transition conflicts 409. CORS allows local JSON GET/POST requests.

## Frontend integration and refinements

The typed HTTP adapter replaces the production mock service. WorkspaceProvider loads an atomic backend snapshot, then refreshes it after mutations. Overview values are taken directly from the dashboard response. Transactions request filtered/sorted pages from FastAPI; export and reset also call the API. Details fetch current data and expose refund/dispute controls. No fictional success or seed fallback is used when offline.

Failed writes remain errors. Successful writes followed by failed refreshes show a refresh error rather than incorrectly declaring the write failed. Retry IDs remain stable after network errors and change after confirmed success. Request cancellation and read-generation checks prevent older reads overwriting newer UI state.

The existing design tokens, responsive shell, accessibility patterns, error boundary and Vite deduplication/prebundling fix remain. Removed the redundant PAYMENT OPERATIONS eyebrow. Initial headings no longer receive programmatic focus; keyboard route navigation retains visible focus. Chart labels remain visible and have hover titles.

## Files

Created backend files: app/models/ledger.py, app/core/clock.py, app/db/repository.py, app/services/seed.py, app/services/ledger.py, app/services/errors.py, app/api/v1/ledger.py and tests/test_ledger.py.

Modified backend files: app/main.py, app/api/v1/system.py, app/models/system.py and tests/test_system.py. Other existing Python files received formatting where applicable. No runtime dependencies were added.

Frontend changes: models/transaction.ts, services/transactions.ts, lib/api.ts, hooks/WorkspaceProvider.tsx, hooks/workspaceContext.ts, pages/Overview.tsx, pages/Transactions.tsx, pages/Refunds.tsx, pages/Disputes.tsx, pages/Settings.tsx, pages/Unavailable.tsx, components/NewTransaction.tsx, components/TransactionDetails.tsx, components/TransactionTable.tsx, App.tsx, index.css and workspace.test.tsx. Added hooks/useOperationId.ts and test-only test/fixtures/workspace.json. Vite configuration and the recovery boundary received formatting only. The JSON test fixture is not imported by production code.

Updated README, ARCHITECTURE, ROADMAP, PROJECT, AGENTS, frontend/README and the design document's demo-storage contract.

## Executed checks

- Backend: 69 tests passed, including the original system tests with the info expectation updated to the actual phase/version.
- Frontend: 19 tests passed, preserving prior interaction coverage through mocked HTTP and adding lifecycle/offline-write checks.
- Type checking, lint and production build passed.
- Ruff undefined/unused-name checks passed. Ruff and Prettier were formatting tools; no runtime packages or future integrations were added.
- Live /workspace returned the original 12 records, pending 1,665,100 paise and recovered 961,800 paise.
- The running HTTP API completed a failed-debit/full-refund lifecycle for 123,450 paise: pending rose from 1,665,100 to 1,788,550, then returned to baseline; recovered rose from 961,800 to 1,085,250. Payment status remained failed. Events were failed -> pending -> processing -> completed. An identical refund-create retry returned the same record. The sample baseline was then restored. Evidence is in phase3-http-verification.json; this is HTTP verification, not a browser pass.

```powershell
# repository root
uvx ruff format backend/app backend/tests
uvx ruff check backend/app backend/tests --select F
backend/.venv/Scripts/python.exe -m pytest -q backend/tests -c backend/pyproject.toml
# frontend directory
npm.cmd exec --yes --package prettier -- prettier --write src vite.config.ts
npm.cmd run typecheck
npm.cmd run lint
npm.cmd run build
npm.cmd run test
```

PowerShell inspection commands read files and checked ports. File edits used apply_patch and Python pathlib scripts. No commit or push was performed.

## Browser verification status

Pending final review. Chrome capture succeeded, but input failed twice with `failed to activate captured window`, including after rebinding a fresh handle. The browser connector reported its host unavailable. A user request to foreground Chrome is pending. Passing unit tests and HTTP checks are not claimed as a browser workflow pass.

## Remaining limitations

Backend restart or Python reload resets records and operation receipts. Other tabs get current state on reload/reconnect; there is no push subscription. Responsive and accessibility review is not a WCAG certification. All financial data and dates remain synthetic. Stop after Phase 3; Phase 4 requires approval.
