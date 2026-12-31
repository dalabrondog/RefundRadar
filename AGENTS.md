# Instructions for coding agents

Read docs/PAYMENT-ANALYTICS.md before Phase 9 changes. Public analytics uses only one pinned official PhonePe release and a validated offline snapshot; never mix source vintages, workspace money or provider test payments into Pulse totals. Preserve Decimal INR strings (not simulator paise), null missing values, calendar-based growth, source hashes/license and typed filters. State/district/national aggregates must never be added together. Preserve the reported district monetary residuals. Public analytics must remain available during a workspace-only database failure. Do not download datasets during requests or use public totals for refund/failure/compensation estimates.

Read docs/RAZORPAY-SANDBOX.md before Phase 8 payment changes. Reject live credentials. Never invent registration details or activate live/bank/billing workflows. Persist intent/reservation before external POST; external calls stay outside replayable repository callbacks. Uncertain outcomes retain reservations and reconcile via GET, never automatic mutation retries. Verify raw signatures and stored identities, then fetch provider state. Keep merchant refunds separate from regulatory compensation. Distinguish mocked provider tests, local signed replay and genuine Test API evidence. Test-only browser control routes must never be imported into production.

## Scope and permission

Phase 10 final testing, DevOps, security audit and portfolio preparation is authorized. Stop after Phase 10 and await review. Preserve functioning features and all existing data. Docker/CI configuration does not authorize installing system software, enabling remote workflows, deploying or pushing. Use only official pinned PhonePe Pulse public aggregates in their separate analytics scope. Never derive failure/refund rates or compensation from Pulse totals. Never commit or push without explicit permission. Reject live credentials and real payments. Do not enable billing, paid services, public deployment or bank-account integrations. Ask before credentials, personal approvals or system-level software. Do not hardcode credentials or expose secrets in logs, images or VITE_ variables. Prefer background work and headless browsers.

## Working approach

Inspect existing files before editing. Preserve user changes. Explain significant decisions in beginner-friendly language. Prefer maintainable small modules; avoid speculative abstractions. Windows/VS Code is the primary environment. Use npm.cmd when PowerShell blocks npm.ps1, and invoke backend/.venv/Scripts/python.exe directly without changing execution policy. This workspace uses uv-managed Python 3.14.3.

## Structure and conventions

Keep frontend and backend dependencies separate. Frontend routes belong in React Router and network requests in src/lib/api.ts. Backend HTTP routes belong in app/api/v1, schemas in app/models, configuration in app/core, business logic in app/services and persistence adapters in app/db. Retain the /api/v1 prefix and response models. Update example configuration and documentation when behavior changes. Read README.md, PROJECT.md, ARCHITECTURE.md and ROADMAP.md first.

## Validation

From backend: .venv/Scripts/python.exe -m pytest -q.
From frontend: npm.cmd run typecheck; npm.cmd run lint; npm.cmd run build.
Run appropriate checks and report actual results. Never claim tests passed unless executed successfully. Keep dependency lockfiles synchronized. Do not install all roadmap technologies in advance.

## Phase 2 visual and data rules

Read and follow [docs/DESIGN.md](docs/DESIGN.md) before UI changes. FastAPI owns synthetic data and dashboard values; do not add a frontend production seed or fake-success fallback. Memory test mode resets on restart; normal local Firestore preserves backend restart and requires completed emulator export/import. Preserve health checks and Vite React deduplication/prebundling. Do not invent regulatory calculations. Also run npm.cmd run test from frontend. Treat jsdom tests as interaction checks, not visual review.

## Phase 5 storage invariants

Read docs/FIRESTORE.md before persistence changes. Only demo-refundradar and an explicit loopback emulator endpoint are allowed. Never discover production credentials or fall back to memory after a database error. Keep frontend database access behind FastAPI. Mutations use repository.run(callback): balance checks, events and receipts must be replayable and atomic. Firestore unit_of_work is a detached read snapshot. Retain receipts across reset/restart. Seed only an absent empty workspace; never overwrite existing local data on startup. Keep ordered entity indexes consistent. Tests use isolated test-* workspaces; never clear the whole emulator or reset the normal demo workspace. Opt into integration with REFUNDRADAR_TEST_EMULATOR; restore proof requires a real export/import cycle. Use the root emulator start/export/restore scripts. Wait for export completion on Ctrl+C. Update locks, example configuration and documentation together.

## Phase 3 invariants

Read docs/PHASE3.md before lifecycle changes. Keep all money in integer paise and payment/refund/dispute statuses independent. Mutations, balance reservations, events and operation receipts share one atomic repository unit of work. Use one Uvicorn worker. Do not claim browser verification unless it was actually performed.

## Phase 6 OCR invariants

Read docs/OCR-PIPELINE.md before changing extraction. Never fabricate recognition, automatically persist OCR output or infer debit/regulatory facts. Keep file content validation, subprocess deadlines, local-only processing and explicit human review. Report missing Tesseract as unavailable. Reported screenshot time is unverified metadata and must never change the simulator clock or date-based rules. Do not log raw screenshots/text or persist them by default.

## Phase 7 assistant invariants

Read docs/AI-RAG.md. No assistant mutation or automatic complaint submission. Keep rule-engine results authoritative and complaint facts local. Only canonical public topics and reviewed public notes may go to Gemini; never send raw messages/history/OCR/screenshots/ledger fields. Generation needs backend key, enable/unbilled-project confirmation and per-request consent. Never enable billing or paid fallback. Keep deadlines/token/rate limits and sanitized provider errors. Citation checks are not semantic proof. Local retrieval must remain clearly labelled when generation is unavailable. Build only pinned local safetensors embeddings; never deserialize untrusted uploaded indexes or download models during requests. Preserve date/version/freshness filtering and report mocked versus genuine model verification honestly.

## Phase 4 regulatory invariants

Read docs/RBI-RULE-ENGINE.md and docs/regulatory/README.md before changing rules. Only verified official RBI provisions may update app/regulations/rules.json; preserve effective intervals, source locators and verification dates. Unknown/partial evidence must not generate fabricated compensation. Keep principal separate from compensation, preserve calendar-day India-time calculations and freeze accrual at full reversal. Complaint drafts are editable text only and must never be sent automatically. Escalation is limited timing guidance, never automatic eligibility. Update source metadata/tests/docs together. The fixed demo clock selects historical rules unless an explicit later scenario is supplied.
