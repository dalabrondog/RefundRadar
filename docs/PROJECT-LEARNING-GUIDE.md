# RefundRadar project learning guide

A condensed reading companion to [FINAL-TECHNICAL-AUDIT.md](FINAL-TECHNICAL-AUDIT.md), checked against the existing source. Paths are relative to the repository root unless a section supplies a shorter directory context. Versions and verification results describe the recorded Phase 10 implementation; this documentation task does not rerun tests or contact external providers.

## 1. Purpose and features

RefundRadar is a local computer science portfolio prototype for understanding Indian digital payment failures, tracking simulated refunds and exploring sourced financial guidance. It demonstrates full-stack engineering rather than connecting a real bank account.

Its eight routes are Overview (`/`), Transactions (`/transactions`), Refund Tracker (`/refunds`), Disputes (`/disputes`), AI Assistant (`/assistant`), Payment Sandbox (`/sandbox`), Payment Analytics (`/analytics`) and Settings (`/settings`). They provide transaction search/filtering/export, independent refund/dispute workflows, sourced regulatory assessments, editable complaint drafts, reviewed screenshot extraction, local retrieval, optional Gemini explanations, Razorpay Test checkout/refunds and public analytics.

Understand these three boundaries first:

| Scope | Data and money | Meaning |
| --- | --- | --- |
| Internal workspace | Synthetic records; integer paise | Simulated debits, recoveries, reservations and disputes |
| Razorpay sandbox | Test records; integer paise | Provider orders, verified Test payments and merchant refunds |
| PhonePe analytics | Published aggregates; Decimal INR strings | Public platform statistics, separate from either ledger |

Regulatory compensation is an educational estimate, separate from refunded principal. Public totals do not establish failure/refund rates, debit evidence or compensation eligibility. No real payments, bank linking, automatic complaint submission or paid fallback is implemented.

## 2. Technology stack and reasons

The following covers the application, supporting runtimes and development tools. Exact transitive pins remain in the lockfiles and [dependency inventory](DEPENDENCY-INVENTORY.json), rather than being repeated here.

| Technology | Actual role and reason |
| --- | --- |
| React / React DOM 19.3.1 | Components, hooks and browser rendering; reusable forms, tables and native-dialog wrappers |
| TypeScript 7.0.2 | Compile-time contracts for API responses, domain models, props and Checkout callbacks; not a substitute for server validation |
| Vite 8.4.4 / React plugin 6.3.1 | Local development server, HMR and production bundling; React deduplication/prebundling prevents duplicate-renderer problems |
| React Router DOM 7.18.8 | Browser routes and navigation through `BrowserRouter`, `Routes` and `Route` |
| Tailwind CSS / Vite integration 4.3.5 | Styling build integration alongside the shared custom design rules in `src/index.css` |
| Lucide React 1.94.0 | Consistent SVG interface icons without a separate illustration system |
| Python 3.14.3 / FastAPI 0.168.3 | Typed backend routes, service composition, dependency injection through app factories and generated OpenAPI documentation |
| Pydantic 2.14.4 / pydantic-settings 2.16.4 | Request/response validation, enums, money constraints, environment configuration and `SecretStr` |
| Uvicorn 0.58.0 / Starlette | ASGI serving, middleware and HTTP infrastructure; one worker suits the bounded local workspace |
| Firestore SDK 2.34.3 / local Emulator | Document persistence and atomic transactions without a billed cloud database; SDK transport uses gRPC and explicit anonymous emulator credentials |
| Firebase CLI 16.0.1 / Java 25 | Starts the emulator and manages export/import; Java runs Firestore, while Node runs the CLI |
| Tesseract 5.5.6.20261219 / pytesseract 0.3.13 | Installed local English OCR engine and Python bridge; screenshots need not leave the machine |
| OpenCV headless 5.1.0.95 / Pillow 13.0.0 / NumPy 2.5.5 | Image validation/orientation, grayscale/contrast/threshold processing and numerical arrays, without a desktop image-processing GUI |
| python-multipart 0.0.37 | Parses screenshot form uploads received by FastAPI |
| Sentence Transformers 6.3.0 / Transformers 5.27.1 / Torch 2.16.0 | CPU execution of the pinned sentence embedding model; retrieves semantically related reviewed passages |
| Hugging Face Hub 2.8.0 / safetensors 0.8.0 | Explicit model setup download and supported safe tensor weights; runtime loading remains local |
| FAISS CPU 1.16.1 | In-memory exact similarity search over normalized 384-dimensional vectors |
| google-genai 3.12.0 / Gemini | Optional generated explanations, gated by backend configuration and per-request consent |
| Requests 2.34.2 / Razorpay REST and Standard Checkout | Server-to-provider HTTPS calls and the hosted Test payment widget; no Razorpay Python SDK is used |
| Python `decimal`, `datetime`, `hashlib`, `hmac` | Exact public monetary calculations, date rules, provenance hashes and standard signature verification |
| Pytest 9.2.0 / FastAPI TestClient / httpx2 2.18.1 | API, service, repository and controlled provider tests |
| Vitest 5.1.2 / Testing Library / user-event / jsdom 29.1.1 | Fast component and interaction checks in a simulated DOM |
| Playwright 1.66.1 | Actual headless browser journeys, screenshots and responsive layout checks |
| Oxlint 1.98.0 / TypeScript compiler | Frontend linting and type checking before delivery |
| Node 24.14.1 / npm 11.11.0 / uv / Git / VS Code | JavaScript tooling, dependency management, Python environment management, version-control tooling and primary Windows development workflow |
| Docker / Compose / Nginx | Prepared local packaging: Python API, Java/Node emulator and an unprivileged static frontend/proxy; runtime execution is unverified |
| GitHub Actions / pip-audit 2.10.1 / npm audit | Prepared automation and dependency review; remote workflow execution is unverified |

PhonePe Pulse is the public data source, not a bank integration. The offline Python ETL needs no pandas, distributed processing framework or live analytics service.

## 3. Important structure

This is a study map, not an exhaustive listing. Datasets, installed dependencies, generated builds, private configuration, caches and model artifacts are omitted.

```text
frontend/
  src/
    main.tsx, App.tsx, index.css
    pages/                 Eight application views
    components/            Forms, dialogs, tables, charts, assessments
    hooks/                 WorkspaceProvider, useWorkspace, useOperationId
    lib/                   api.ts, razorpayCheckout.ts
    models/                TypeScript domain contracts
    services/              transactions.ts, regulatory.ts, analytics.ts, storage.ts
    utils/                 finance.ts, regulatory.ts
    *.test.tsx             Interaction tests
  vite.config.ts, package.json, package-lock.json, Dockerfile
backend/
  app/
    main.py                create_app() and middleware/router composition
    api/v1/                System, ledger, regulatory, OCR, assistant, sandbox, analytics
    core/                  Settings, clock and request protections
    models/                Pydantic contracts
    db/                    repository.py and firestore.py
    services/              Ledger, regulatory, OCR, analytics, rag/, payments/
    regulations/           Versioned rules and source metadata
  scripts/                 Model build, evaluation and public ETL commands
  tests/                   Unit, contract, integration and test-only fixtures
  requirements.in, requirements.txt, Dockerfile
scripts/                   Emulator, browser, security and verification runners
docker/                    Emulator image/runner and Nginx configuration
.github/workflows/ci.yml    Prepared automated verification
security/                  Reviewed dependency findings
docs/                      Design, subsystem explanations and audit reports
README.md, PROJECT.md, ARCHITECTURE.md, ROADMAP.md, AGENTS.md
compose.yaml, compose.secrets.example.yaml, firebase.json, firestore.rules
```

Use `README.md` for setup, `docs/DESIGN.md` for visual conventions and subsystem guides when studying their invariants. Inspect `.env.example` for setting names; never copy private `.env` values into notes.

## 4. Frontend and backend architecture

### Frontend

`frontend/src/main.tsx` mounts `App` inside `StrictMode` and `RenderErrorBoundary`. `App()` in `src/App.tsx` composes `BrowserRouter`, `WorkspaceProvider` and `Shell`; the shell supplies navigation, status and shared transaction dialogs.

`WorkspaceProvider()` in `src/hooks/WorkspaceProvider.tsx` owns the current backend snapshot, loading/error/notice state and mutation callbacks. Its `load()` uses a generation counter to prevent older responses replacing newer state. `mutate()` performs a write and refreshes the snapshot without falsely reporting a completed write as failed when only refresh fails. Components consume this through `useWorkspace()`.

`transactionService` in `src/services/transactions.ts` translates API contracts into UI models with `toTransaction()` and `toSnapshot()`. It does not calculate authoritative balances. `request()` and the `api` object in `src/lib/api.ts` centralize fetch, deadlines, cancellation and `ApiError`. OCR, assistant and sandbox calls have longer deadlines than ordinary requests. `useOperationId()` retains the same operation UUID for an unchanged retry payload.

`NewTransaction`, `TransactionDetails`, `ScreenshotUpload` and `RegulatoryAssessment` connect forms to domain workflows. `src/utils/finance.ts` provides `parsePaise()`, `inr()` and `dateLabel()`. The shared `Dialog` supports focus restoration, busy-state protection and suspension while hosted Checkout is open. There is no direct browser Firestore access or production fake-success dataset.

### Backend

`create_app()` in `backend/app/main.py` constructs the repository and domain services, attaches them to `application.state`, registers middleware and includes router factories under `/api/v1`. Injectable repository/provider/service arguments support isolated tests.

The layers have separate jobs:

| Layer | Examples | Responsibility |
| --- | --- | --- |
| HTTP | `api/v1/ledger.py`, `create_ledger_router()` | Parse requests, choose response models and delegate |
| Contracts | `models/ledger.py`, `CreateTransaction`, `TransactionView` | Validate types, required facts, enums and money |
| Business logic | `services/ledger.py`, `LedgerService` | Enforce balances, transitions, events and idempotency |
| Persistence | `db/repository.py`, `db/firestore.py` | Commit consistent state and reconstruct typed records |
| Configuration | `core/config.py`, `Settings` | Load backend environment settings and enforce local/Test boundaries |

`DomainError` in `services/errors.py` gives expected failures stable codes/messages. Unexpected errors are sanitized. Memory storage is an explicit test option, never a fallback after Firestore fails.

## 5. Database schema and relationships

Firestore uses project `demo-refundradar`, database `(default)` and root `workspaces/{workspace}`. Native development uses `demo`; isolated tests use `test-*` workspaces. `FirestoreLedgerRepository.__init__()` accepts only an explicit loopback emulator endpoint and constructs an anonymous client.

| Location under workspace | Stored role and relationships |
| --- | --- |
| Root document | Schema version, revision, synthetic clock tick and ordered entity-ID indexes |
| `transactions/{id}` | Reference, merchant, amount/debit paise, method, scenario, payment status, declared failure context and dates |
| `refunds/{id}` | `transaction_id`, amount, status, expected/completion dates and reference; many refunds can reference one transaction |
| `disputes/{id}` | `transaction_id`, reason, independent status and timestamps |
| `events/{id}` | `transaction_id`, entity ID/type, prior/new state and event description |
| `operations/{operation_id}` | Request signature, response-model identity and original typed response for ledger replay |
| `sandbox_orders/{id}` | Separate provider order; nested payment/refund maps and events, Test/evidence labels and synchronization state |
| `sandbox_operations/{id}` | `order_id`, kind, request signature and durable operation phase |
| `sandbox_webhooks/{id}` | `order_id`, event, digest and origin for webhook deduplication |

Relationships are enforced by services rather than SQL foreign keys. Sandbox records do not become simulator transactions. Rules, public analytics, screenshot content and conversation history are not these Firestore collections; drafts remain local editable text.

`LedgerRepository` defines `run(operation)` and `unit_of_work()`. In Firestore, `run()` loads a workspace transactionally, executes the callback and writes changes with `_load()`/`_write()`. A guard document and local workspace lock preserve consistency. `unit_of_work()` returns a detached read snapshot and rejects writes through it.

Only an absent empty workspace is seeded by `seed_state()`. Existing records are not overwritten at startup. Backend restarts preserve records; emulator restarts require a completed export/import. An unexpected shutdown can lose unexported changes.

## 6. Important API endpoints

All paths below have prefix `/api/v1`. See running `/docs` for full schemas and the final audit for all 50 operations.

| Method and path | Purpose |
| --- | --- |
| `GET /health`, `/info`, `/storage` | Process liveness, app metadata and separate database diagnostics |
| `GET /workspace`, `/dashboard` | Consistent cross-page snapshot and derived overview |
| `GET /transactions`, `/transactions/{id}` | Search/filter/sort/paginate or inspect a transaction |
| `POST /transactions` | Create a validated synthetic payment with `operation_id` |
| `GET /transactions/export.csv` | Export all matching rows, not just the current page |
| `POST /transactions/{id}/refunds` | Reserve a simulated refund amount |
| `POST /refunds/{id}/transitions` | Move through allowed refund states |
| `POST /transactions/{id}/disputes`, `/disputes/{id}/transitions` | Create/update a simulated dispute |
| `GET /regulatory/rules`, `/regulatory/sources` | Inspect reviewed rules and provenance |
| `POST /regulatory/evaluate`, `/regulatory/compensation` | Deterministic standalone assessment |
| `GET /regulatory/transactions/{id}/evaluation` | Assess existing transaction facts |
| `POST /regulatory/transactions/{id}/complaint-draft` | Generate editable text without sending it |
| `POST /regulatory/escalation` | Limited grievance timing guidance |
| `GET /ocr/status`; `POST /ocr/extract` | Engine availability and multipart screenshot extraction |
| `GET /assistant/status`; `POST /assistant/ask` | Retrieval/generation readiness and scoped assistance |
| `GET/POST /sandbox/orders` | List/create separate Test orders |
| `GET /sandbox/orders/{id}/checkout` | Public Test Checkout configuration |
| `POST /sandbox/orders/{id}/verify`, `/sync`, `/refunds` | Verify callback, reconcile or request merchant refund |
| `POST /sandbox/webhooks/razorpay`, `/sandbox/webhooks/replay` | Signed provider endpoint and explicitly labelled local replay |
| `GET /analytics/summary`, `/trends`, `/categories`, `/states`, `/districts`, `/compare` | Typed public analytics with period/region/metric filters |
| `GET /analytics/metadata`, `/periods`, `/license` | Provenance, actual available quarters and license |

`POST /demo/reset` is a deliberate workspace reset with UI confirmation; it is not a reconnection tool. Test-only `_test` routes exist in browser fixtures, not production router registration.

## 7. Algorithms and business logic

**Exact money and independent states.** `LedgerService._view()` derives recovered, pending/reserved and refundable paise. A payment can be failed while its refund is completed; one combined status would lose that information. Display status is a presentation summary.

```text
recovered = sum(completed refunds)
reserved = sum(pending and processing refunds)
refundable = debited - recovered - reserved
```

For example, a synthetic INR 1,000.25 debit is `100025` paise. Reserving `25025` leaves `75000` available; completion moves that amount into recovered, while failure releases the reservation. `create_refund()`, `_new_refund()`, `_change_refund()` and `transition_refund()` enforce this atomically. Allowed refund transitions are pending → processing/failed and processing → completed/failed; terminal states cannot advance. Disputes have their own transition map.

**Idempotency.** `LedgerService._mutate()` checks the operation UUID and canonical request signature inside `repository.run()`. An identical retry returns its original receipt; a different payload with the same UUID conflicts. Balance changes, events and receipt commit together. Firestore callbacks may replay, so they contain no provider network calls.

**Rules.** `load_catalog()` validates versioned rules/source metadata. `RegulatoryEngine.evaluate()` selects by payment facts and transaction-date effective interval, calculates India-time calendar deadlines and withholds estimates when evidence is insufficient. `RegulatoryService.evaluate_view()` supplies transaction/reversal facts; split or partial reversals require review, even if separate refunds together recover the principal. A qualifying single full reversal supplies the accrual cutoff. `complaint()` builds text from the same copied transaction aggregate. `escalation()` supplies timing guidance, not automatic eligibility. `DemoClock` fixes the simulator date at 20 December 2026.

**Public analytics.** `services/analytics_ingestion.py::normalize()` validates one pinned PhonePe release, preserving Decimal INR, nulls, hashes, license and district monetary residuals. `AnalyticsService._load_dataset()` verifies the offline snapshot and caches indexed rows. `summary()`, `growth()` and `percent()` compare exact prior calendar quarters/years; missing or zero baselines produce null growth. National totals sum states once, never national + state + district rows. No request-time dataset download or refund/failure inference occurs.

## 8. OCR, RAG, Gemini and Razorpay

### OCR: image → reviewed draft

`api/v1/ocr.py::create_ocr_router()` receives a multipart file. `OCRService.extract()` in `services/ocr.py` starts a disposable worker with a deadline, two-slot concurrency bound and `worker_environment()` allowlist.

`ocr_pipeline.py::decode_image()` verifies actual PNG/JPEG/WebP content, a 4 MiB limit, 12 megapixels and 5,000-pixel edges. `prepare()` handles grayscale, CLAHE contrast, median denoising and optional Otsu thresholding. `process()` calls Tesseract English; automatic mode compares original/contrast passes by fields found and confidence. `ocr_parser.py::extract_fields()` parses typed candidates and marks disagreeing readings ambiguous.

The frontend's `ScreenshotUpload` and `NewTransaction.applyOCR()` populate editable fields. The user independently declares outcome/debit facts and confirms review before `POST /transactions`. Extraction never saves a transaction. Recognized “failed” text is not proof of a debit; reported screenshot time never changes regulatory dates.

### RAG: question → applicable local passages

`services/rag/knowledge.py::corpus()` builds reviewed catalog paraphrases, not a complete archive of RBI PDFs. `chunk()`, `fingerprint()` and `applicable()` support chunking, versioning and effective-date/freshness filtering.

`backend/scripts/build_rag.py` explicitly downloads the pinned `all-MiniLM-L6-v2` revision when requested. `LocalIndex.embed()` loads local safetensors weights on CPU and normalizes 384-dimensional vectors. `build()` writes JSON vectors/manifests; `load()` verifies hashes, shape, finiteness and norms before constructing FAISS `IndexFlatIP`. `search()` applies score/date filters and returns top passages. No uploaded pickle/native index or request-time model download is accepted.

`AssistantService.ask()` in `rag/assistant.py` retrieves locally, attaches deterministic assessment/draft facts for selected transactions and abstains when evidence is missing. `canonical_topic()` restricts public generation topics; it is a scope filter, not a complete prompt-injection solution.

### Gemini: optional wording, not financial authority

`GeminiProvider.generate()` in `rag/gemini.py` requires a backend key, enabled/unbilled-project confirmation and request consent. `prompt_for()` sends only a canonical public topic and reviewed passages—not raw questions, history, screenshots, OCR or ledger fields.

`reserve()` limits requests to three/minute and twenty/day per process; generation allows one concurrent request, a configured deadline, one attempt and a token cap. `validate_answer()` checks passage IDs, exact supporting substrings, numeric claims and prohibited promises/URLs. Citation checks do not prove semantic truth. Quota, credentials, timeout and invalid-output errors are sanitized; local passages remain available without a paid fallback. Complaint facts stay local.

### Razorpay: intent → provider → verified state

`SandboxService` in `services/payments/sandbox.py` provides `claim()`, `create()`, `checkout()`, `verify()`, `reconcile()`, `refund()` and `webhook()`. `RazorpayTestProvider.call()` uses documented HTTPS REST endpoints with backend-only Test credentials; `Settings.test_gateway_only()` rejects live IDs.

`claim()` persists intent/reservation before external POST. The call happens outside replayable repository callbacks. Uncertain results retain reservations and reconcile with GET instead of automatically repeating a mutation.

`frontend/src/lib/razorpayCheckout.ts::loadCheckout()` loads Standard Checkout. `OrderDetails.checkout()` in `pages/Sandbox.tsx` opens it and sends returned identifiers/signature to FastAPI. The native dialog temporarily suspends so it does not block the hosted widget. `verify()` checks the stored order binding and HMAC using `compare_digest`, then fetches provider state; a browser callback alone cannot establish capture.

`webhook()` verifies raw-body signatures, event identity/digest and known order bindings, then reconciles provider state. Duplicate events do not create duplicate financial effects; conflicting bytes are rejected and older states cannot regress capture. Merchant refunds remain separate from regulatory compensation. Test mocks, local signed replay and genuine Test API evidence carry different labels.

## 9. How components communicate

```mermaid
flowchart LR
  UI[React browser] -->|HTTP JSON or multipart| API[FastAPI routers]
  API --> Services[Domain services]
  Services -->|atomic callbacks| DB[(Local Firestore Emulator)]
  Services --> Rules[Versioned regulatory catalog]
  Services -->|bounded subprocess| OCR[Local Tesseract and OpenCV]
  Services --> RAG[Local embeddings and FAISS]
  RAG -. consented public context .-> Gemini[Gemini API]
  UI -. hosted Test widget .-> Checkout[Razorpay Checkout]
  Services -. Test HTTPS REST .-> Razorpay[Razorpay Test API]
  Services --> Public[Validated offline public analytics]
```

A typical write travels: `NewTransaction.submit()` → workspace `create` callback → `transactionService.create()` → `api.post()` → ledger router → `LedgerService.create_transaction()` → `_mutate()` → repository commit → typed JSON → snapshot refresh → React render.

Native ports are frontend 5173, FastAPI 8000, Firestore 8080 and emulator UI 4000. `VITE_API_BASE_URL` is public browser configuration; backend `.env` holds private configuration. `useHealth()` checks process status, while `/storage` reports database availability. Public analytics has no repository dependency and remains usable during a workspace-only database failure.

## 10. Testing, security and deployment readiness

The final audit records **320 backend tests and 62 frontend tests**, plus successful typecheck, lint, production build and actual browser verification. These are prior executed results, not new results from writing this guide.

`backend/tests/` covers state machines, balances, receipts, regulatory dates, OCR, repository contracts, assistant privacy/errors, sandbox reconciliation and security. `frontend/src/*.test.tsx` checks interactions with Vitest/jsdom; it cannot prove real layout. Playwright verifiers cover rendered journeys and responsive screenshots.

`scripts/verify-phase10.mjs` and `ci-phase10.py` create isolated services/workspaces, perform real emulator export/stop/import, run suites and browser journeys, then verify backend-restart persistence. `verify-native-smoke.mjs` checks the normal running app read-only. Real OCR/retrieval evaluations are small: OCR 35/43 fields correct on six synthetic layouts; retrieval Hit@1 0.90 and Recall@4 1.00 on ten answerable cases. They are not general accuracy guarantees. Phase 10 provider tests are mocked; earlier genuine Gemini/Razorpay evidence is documented separately.

Security boundaries include `LocalRequestGuard`, `TrustedHostMiddleware`, `UploadLimit`, `SanitizedErrorBoundary`, Pydantic validation, restricted OCR environment, Test-only provider validation and signature checks. `.gitignore`/`.dockerignore` exclude secrets and generated artifacts. `security_scan.py` checks source/build/text artifacts; `check-dependency-audits.py` enforces an expiring reviewed-findings policy. The recorded audit retains moderate Firebase CLI findings and an unpatched Pillow advisory with scoped TIFF/ImageMath exposure mitigations; it does not claim vulnerability-free dependencies.

This remains an unauthenticated single-user local prototype. Host/Origin checks are not authentication. Aggregate workspace reads and growing receipts limit scalability; emulator exports are not crash durability. Dockerfiles/Compose provide separate local volumes and nonroot runtimes, but actual containers were not executed. GitHub Actions is prepared with pinned commits and no provider secrets, but remote execution is unverified. Genuine internet webhook delivery, physical-device/screen-reader review and production authorization/operations remain outstanding. No public deployment or billing is part of the delivered scope.

## 11. Recommended beginner study order

| Step | Read and trace | Learning goal |
| --- | --- | --- |
| 1 | `README.md`, this guide, `docs/DESIGN.md` | Understand local scope, data boundaries and visible workflows |
| 2 | `frontend/src/main.tsx`, `frontend/src/App.tsx`, `frontend/src/pages/Overview.tsx` | Follow mounting, components, props and routes |
| 3 | `frontend/src/models/transaction.ts`, `frontend/src/utils/finance.ts`, `frontend/src/components/TransactionTable.tsx` | Learn typed domain data, formatting and accessible tables |
| 4 | `frontend/src/hooks/WorkspaceProvider.tsx`, `frontend/src/hooks/useWorkspace.ts`, `frontend/src/services/transactions.ts`, `frontend/src/lib/api.ts` | Follow state, effects, async requests, cancellation and errors |
| 5 | `backend/app/main.py`, `backend/app/core/config.py`, `backend/app/api/v1/system.py` | See app composition, settings and a small endpoint |
| 6 | `backend/app/models/ledger.py`, `backend/app/api/v1/ledger.py`, `backend/app/services/ledger.py` | Trace one transaction, then a refund; understand validation versus business logic |
| 7 | `backend/app/db/repository.py`, `backend/app/db/firestore.py`, `backend/tests/test_repository_contract.py` | Understand repository abstraction, atomicity, retries, receipts and persistence tradeoffs |
| 8 | `backend/app/services/regulatory.py`, `backend/app/models/regulatory.py`, `docs/RBI-RULE-ENGINE.md` | Trace rule selection, missing evidence, calendar dates and read-only drafts |
| 9 | `backend/app/services/ocr.py`, `backend/app/services/ocr_pipeline.py`, `backend/app/services/ocr_parser.py`, `frontend/src/components/ScreenshotUpload.tsx` | Follow an image into uncertain fields and explicit human review |
| 10 | `backend/app/services/rag/knowledge.py`, `backend/app/services/rag/index.py`, `backend/app/services/rag/assistant.py`, `backend/app/services/rag/gemini.py` | Separate retrieval, deterministic facts, optional generation and privacy |
| 11 | `backend/app/services/payments/sandbox.py`, `backend/app/services/payments/razorpay.py`, `frontend/src/pages/Sandbox.tsx` | Study distributed uncertainty, reservations, verification and reconciliation |
| 12 | `backend/app/services/analytics_ingestion.py`, `backend/app/services/analytics.py`, `frontend/src/pages/Analytics.tsx` | Learn ETL, precision, provenance and calendar comparisons without reading raw datasets |
| 13 | Domain tests, `scripts/verify-phase10.mjs`, `backend/app/core/local_security.py`, Compose and CI files | Connect implementation invariants to measured evidence and delivery limitations |

For each step, explain one request from button to response, identify who owns the data and read a relevant test before following another feature. Start with health and manual transactions; model internals and provider uncertainty are easier once those layers are clear. Practice changes only in an approved isolated test scope, preserving the normal workspace and project permissions.
