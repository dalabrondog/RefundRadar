# System architecture

## Phase 13B resource-compatible runtime

Pinned MiniLM quint8 ONNX inference replaces the normal PyTorch/Sentence Transformers execution path. The local Tokenizers pipeline preserves 256-token truncation, masked mean pooling, 384 dimensions and normalized FAISS inner products. A new corpus fingerprint keeps quantized vectors separate from earlier indexes. Lazy embedding sessions are released after each batch; FAISS and one validated analytics snapshot remain cached, with shared repeated labels. OCR uses sequential preprocessing/recognition processes under one deadline, tiled buffers, bounded multipart admission and a shared OCR/RAG native-work slot. Native thread pools are bounded. Firebase identity, atomic ledgers, regulatory rules and Gemini privacy boundaries are unchanged. Railway requires hosted Firebase mode; optional sealed server credential JSON supports official SDKs without writing keys to disk. See docs/RAILWAY-DEPLOYMENT.md for measurements and the pending owner-approved Linux container workflow.

## Phase 12 authenticated architecture

Native local mode retains its loopback demo. Opt-in emulator/Firebase modes verify ID tokens in AuthBoundary; a request ContextVar carries a verified Principal into FastAPI's synchronous worker pool. UserRepository selects a UID-derived private repository, checks owner metadata and delegates existing atomic callbacks. Firestore emulator mode uses anonymous loopback credentials; separate cloud mode uses explicit matching projects and server ADC. Authenticated workspaces start empty; the native demo is never migrated into another account. Namespaced provider receipts and durable receipt-to-owner routing resolve signed webhooks before entering a private ledger. Shared Firestore quota documents bound expensive/provider/generation operations. The browser owns session UI and sends tokens through the existing API client; it never accesses Firestore directly. See docs/HOSTING-READINESS.md. Earlier architecture sections remain history.

## Final architecture and delivery

Phase 10 supersedes historical phase stop instructions below. Preserve all Phases 1-9; the current delivery adds local security hardening, reproducible isolated verification, optional Docker packaging, prepared CI and portfolio documentation. Native Windows is the measured environment. Docker and remote CI execution remain unverified; no deployment, billing, commit or push is authorized. See [the final audit](docs/FINAL-TECHNICAL-AUDIT.md) and [current setup](README.md). Stop after Phase 10 and await owner review. Historical sections below explain implementation decisions rather than current authorization.


## Phase 9 public analytics architecture (current)

An explicit offline Python ETL fetches only pinned official PhonePe transaction subtrees, validates/normalizes source records with Decimal and writes data/phonepe/pulse.json, its checksum manifest and original license. Every source file has provenance/hash metadata. Native Python is sufficient for roughly 29,000 rows; no pandas or new service is required. The normalizer preserves source nulls, restated-release boundaries and small monetary reconciliation residuals. National values sum state-map rows once; district/category views never inflate those totals.

AnalyticsService lazily validates and caches this snapshot under a lock. The versioned typed analytics router handles period, summary, trends, categories, state/district ranking, comparison and provenance/license requests. It has no ledger/Firestore/Gemini/Razorpay dependency and makes no runtime network requests. Missing data fails explicitly rather than inventing metrics. Growth compares exact calendar periods; missing/zero baselines remain null. INR decimal strings are distinct from the simulation's integer paise.

React Router activates Payment Analytics with a shared typed API service, native controls, HTML/CSS bar charts, single active keyboard/hover tooltip, exact-value tables and CSV with license/provenance. Public page framing replaces synthetic demo context; the route bypasses workspace-loading failure while preserving normal routing and all workspace pages. Request cancellation prevents stale results from replacing current filters. Browser fault injection confirms database-only workspace failure does not block public analytics. See docs/PAYMENT-ANALYTICS.md for schema, algorithms, actual coverage and measured source/browser evidence.

## Phase 8 sandbox architecture (current)

Genuine verification found and fixed two integration issues: native dialog top-layer interception of hosted Checkout, and double-counting Razorpay's pending-inclusive amount_refunded aggregate. Shared dialogs now support temporary suspension; the sandbox closes/restores them around the provider widget and disables automatic checkout retry. One backend balance helper separates processed refunds, known pending/unconfirmed reservations and unexplained provider aggregates; pending amounts are counted once and failed pending aggregates can decrease. Regression tests, real hosted checkout and API-confirmed processed refunds validate these changes. Backend restart/Firestore persistence and unchanged internal ledger were observed. All details and actual evidence are in docs/RAZORPAY-SANDBOX.md.

The `/sandbox` React route uses the shared API client and a separate FastAPI sandbox service. A documented HTTPS REST adapter accepts only Test credentials. Pydantic validates strict integer paise; provider amounts/currency/receipt/payment binding are checked before confirmed state is stored. Hosted Checkout returns untrusted references/signature, which the backend verifies against its stored order and provider GETs. Simulator totals and RBI calculations stay separate from ordinary merchant refunds.

Each external mutation first reserves an operation UUID and stable receipt in one atomic repository callback, then calls Razorpay outside that callback. Refund reservations survive uncertain outcomes. GET reconciliation and monotonic status merging resolve accepted requests without repeating POSTs. Three additive Firestore collections share the workspace guard: sandbox_orders, sandbox_operations and sandbox_webhooks. Raw-body HMAC, persisted event/digest receipts and API reconciliation handle duplicates and older notifications. Local signed replay is explicitly labelled. There is no public tunnel or genuine provider-delivery claim. See docs/RAZORPAY-SANDBOX.md for bounds, setup and evidence.

## Phase 7 assistant architecture (current)

The Assistant page calls a typed read-only FastAPI router. A reproducible catalog-paraphrase ingestion pipeline preserves reviewed RBI metadata/temporal scope. Pinned local all-MiniLM-L6-v2 CPU embeddings feed a normalized inner-product FAISS index. Validated bounded JSON artifacts reconstruct the in-memory index without pickle/native untrusted index loading. Retrieval filters effective/verification dates and exposes source links. Transaction assessments and complaint facts continue to come from RegulatoryService without mutation.

Gemini is an optional official SDK adapter, gated by backend key/enable/unbilled-project confirmation and per-request consent. It receives a canonical public topic plus retrieved public notes, never original messages, screenshots, OCR or ledger fields. Structured citation/exact-support validation and bounded generation fail back to labelled local evidence on provider errors; there is no fake generated-success response. The SDK uses the API's JSON Schema option to preserve strict schema constraints. Numeric financial results remain separately deterministic. Chat history stays in page memory. Genuine Gemini RAG and headless browser flows are now verified. See docs/AI-RAG.md for limits, setup, actual retrieval metrics and browser evidence.

## Phase 6 OCR architecture (current)

React sends a bounded multipart screenshot through the shared API client to FastAPI. A disposable local Python worker validates actual image content, normalizes EXIF orientation, compares original/contrast preprocessing and calls Tesseract. A conservative labelled-text parser returns candidate fields, recognition scores and uncertainty. Uploading/extracting never accesses the ledger repository. The user applies editable fields, explicitly chooses outcome/debit and confirms the complete draft before the existing idempotent transaction API persists it to Firestore. Raw images/text are not stored as ledger evidence. Optional reported_time is unverified metadata, independent of simulator timestamps and regulatory dates. See docs/OCR-PIPELINE.md for limits and measured verification status.

## Phase 5 architecture (current)

This section supersedes historical temporary-storage descriptions below. React uses the shared FastAPI client; only FastAPI accesses the local Firestore Emulator. Configured adapters implement repository.run(callback), allowing the complete validation/reservation/event/receipt mutation to replay atomically on contention. Existing read APIs use detached coherent snapshots. A workspace guard and stable entity indexes coordinate transactions, refunds, disputes, events and persisted operation receipts. Dashboard values derive from that snapshot rather than separate counters.

Only demo-refundradar and an explicit loopback endpoint are accepted, with anonymous emulator credentials and no production discovery/fallback. In-memory storage remains for isolated tests. Database failures return 503; /health remains process liveness and /storage separately reports availability. Settings remains reachable during workspace failures. Backend restart preserves records; emulator restart requires completed export/import. Initialization seeds only an absent empty workspace; confirmed resets preserve receipts. Regulatory JSON, integer-paise calculations and independent statuses are unchanged.

This small aggregate design reads all workspace documents, bounds atomic writes and retains growing receipts; it is not production payment infrastructure. Run one Uvicorn worker. See [docs/FIRESTORE.md](docs/FIRESTORE.md) for schema, commands, dependencies, limits and actual verification. Earlier phase sections below are retained as history. A commit deadline now gets one fresh-transaction retry; persisted operation receipts protect against uncertain duplicate commits. Other database failures remain explicit 503 responses.

## Phase 4 architecture (current)

Typed React regulatory services use the shared API client. Versioned FastAPI routers validate Pydantic requests and call RegulatoryService/RegulatoryEngine. The engine loads a validated JSON catalog at startup; rates, deadlines, conditions, methods and effective intervals are separate from the calculation algorithm. It performs no network requests. Source/rule endpoints expose citation metadata; Swagger documents response models.

Transaction assessment and deterministic complaint drafts read one copied ledger aggregate. They never mutate reservations, events, receipts or balances. The existing repository atomicity contract remains unchanged. Date-only input represents India calendar dates; aware timestamps convert to UTC+05:30. Money stays integer paise; unsupported/unknown/partial evidence yields no monetary estimate. Full reversal stops accrual. Principal and compensation remain distinct.

Transaction details show eligibility/explanation/source/draft controls. Refund Tracker hosts the standalone calculator/source register; Disputes hosts selected Ombudsman timing checks. UI declarations never imply bank verification or guaranteed awards. Existing design tokens, routing, health checks and React deduplication remain. No persistence, cloud, AI, OCR or payment provider integration is introduced. No new environment configuration or dependency is needed. See [docs/RBI-RULE-ENGINE.md](docs/RBI-RULE-ENGINE.md) for algorithms, endpoints, limitations and source versions.

## Phase 3 lifecycle architecture

This section supersedes the historical Phase 2 frontend-memory description below. React pages call a typed API service; FastAPI routers delegate to LedgerService and its LedgerRepository unit-of-work interface. Pydantic models separate payment, refund, dispute and event states. Money stays integer paise.

The in-memory repository serializes operations with an RLock and restores state on exceptions. Balance checks, reservations, entity/event writes and idempotency receipts are atomic. Deep copies prevent callers mutating stored records. One repository is injected per application instance. Run one Uvicorn worker; this is not distributed or durable storage.

GET /workspace returns an atomic revision containing transaction views, refund/dispute records and backend-calculated dashboard values. Table queries and CSV filtering run server-side. WorkspaceProvider refreshes after successful mutations, and details refetch current records. No production frontend dataset or successful-response fallback remains. Browser refresh preserves records; backend restart/reset restores samples.

The fixed demo clock is 20 December 2026. Lifecycle refund estimates are simulated; Phase 4 regulatory deadlines are separately sourced. UUID operation IDs make identical retries idempotent and conflicting reuse a 409. Receipts survive explicit reset within the process to prevent delayed duplicate writes. A future Firestore adapter must preserve this atomic contract; it is not implemented.

See [docs/PHASE3.md](docs/PHASE3.md) for state diagrams, API inventory, files, tests, limitations and actual browser verification status. The existing design system and Vite dependency fixes are preserved.

## Request flow

Browser at localhost:5173 | React landing page | reusable fetch API client | FastAPI at localhost:8000 | /api/v1/health | validated JSON response | visible status.

The frontend and backend are separate programs in one repository. This keeps setup and documentation together while allowing each program to have its own dependencies and tests.

## Frontend

Phase 2 replaces the landing page with a responsive operations shell and seven React Router destinations. App.tsx assembles routes, navigation and modal entry points. Pages live in src/pages, reusable widgets in src/components, contracts in src/models, the memory-only adapter in src/services and formatting/summary/export logic in src/utils.

WorkspaceProvider owns shared synthetic records, loading, error and notification state. The TransactionService interface provides list/create/reset operations, so a later approved network adapter can replace the mock without changing page contracts. Current mutations only affect browser memory. The fixed demo clock makes overdue examples reproducible; dates are not regulatory calculations.

The existing src/lib/api.ts remains the real backend health client. useHealth manages checking/online/offline state and manual reconnection with request cancellation and timeout. Backend health is independent of demo storage. No transaction requests are sent to FastAPI.

Central visual tokens and responsive CSS live in src/index.css; docs/DESIGN.md defines the visual system. Lucide supplies icons. A small CSS bar chart exposes the same derived values in visible labels and an accessible description. Native dialogs provide modal semantics. Vitest and Testing Library use jsdom for interaction tests; real-browser layout and accessibility review remain outstanding.

## Backend

- `app/main.py`: application factory, middleware and router assembly.
- `app/api/v1/system.py`: HTTP routes under /api/v1.
- `app/models/system.py`: Pydantic response contracts.
- `app/core/config.py`: validated environment settings, read from backend/.env or process environment.
- `app/services/`: reserved for future business logic.
- `app/db/`: reserved for future database adapters.
- `tests/`: isolated TestClient tests with explicit configuration.

The factory lets tests construct an app without depending on local .env values. Routers handle HTTP; future services will handle business rules, and adapters will handle storage. Empty packages establish boundaries without implementing future features.

GET /api/v1/health returns status and service name. This is a process health check, not a check of any external system. GET /api/v1/info returns name, version, environment, phase and a synthetic-data-only indicator.

CORS allows the two local frontend origins, GET requests and expected request headers. Browsers use CORS to decide whether frontend JavaScript may read a different origin's response. CORS is not authentication. Both servers bind locally. No authentication or sensitive data is part of Phase 1.

## Choices and extension points

React/TypeScript supplies reusable UI and compile-time checks. FastAPI/Pydantic supplies structured API contracts and interactive API documentation. Pydantic Settings supplies validated environment configuration without credentials. Uvicorn runs the backend. Pytest checks behavior; Oxlint (from the current Vite template) checks frontend code. Lockfiles capture versions for reproducibility.

Later approved phases may introduce Firestore Emulator, Gemini free tier, Sentence Transformers/FAISS RAG, Tesseract/OpenCV, Razorpay Sandbox, PhonePe Pulse, Playwright, Docker and GitHub Actions. None is configured now. No persistence or AI is required for the current request flow.

Implementation references: [Vite setup](https://vite.dev/guide/), [Tailwind Vite integration](https://tailwindcss.com/docs/installation/using-vite), [FastAPI environment settings](https://fastapi.tiangolo.com/advanced/settings/).
