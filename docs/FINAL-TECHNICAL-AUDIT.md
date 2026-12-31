# Final technical audit

Review date: 27 December 2026. Scope: the authorized ten-phase local portfolio prototype. No public deployment, Git commit/push, billing activation, bank integration or real payment was performed. Native Windows/VS Code is the measured environment. Historical phase reports remain useful evidence but their old stop instructions are superseded by this final scope.

## Delivery and evidence boundaries

The application retains its eight routes and all prior features. Phase 10 adds targeted local security fixes, an isolated reproducible verification runner, Docker packaging, a prepared GitHub Actions workflow, current setup documentation and synthetic demonstration assets. The palette and design system are preserved; no decorative redesign or new application framework was introduced.

**Native automated verification:** 320 backend tests and 62 frontend tests pass. TypeScript, Oxlint and production build pass. The comprehensive runner uses its own Firestore emulator on 8180 and test API/UI on 8002/5175. It creates an isolated export proof, exports the emulator, stops it, imports it into a new process and tests the restored snapshot. It then exercises actual headless Chrome and restarts the test backend against the same workspace. Native demo services stay separate.

**Containers:** Docker CLI/Desktop were absent. Official image tags/digests were checked, Compose and the optional private-file overlay passed the official JSON schema and semantic checks, but no image build or container startup/persistence/Checkout test was run. See [DOCKER.md](DOCKER.md). Static validity is not runtime proof.

**CI:** `.github/workflows/ci.yml` is prepared with immutable action commit SHAs, read-only repository permissions, no persisted checkout credential and no provider secrets. Its local test commands are exercised here. The workflow has not been pushed, activated or run on GitHub; Ubuntu/container behavior remains unverified. Review the owner's account allowances before any remote usage that might be billable.

**External AI/payments:** Phase 10 sends no Gemini requests and makes no genuine Razorpay mutations. Controlled tests cover generation schemas/citations/quota/errors and mocked provider payments. The genuine Gemini and Test API evidence recorded in Phases 7/8 is historical evidence, not a new Phase 10 live verification. Genuine internet webhook delivery is still unconfigured. A locally signed replay is labelled as such.

**Data preservation:** the normal workspace's complete snapshot and sandbox order list are compared with the saved pre-audit baseline: 15 synthetic transactions and five sandbox orders. They remain identical. A separate verified backup was exported before changes. Tests only mutate `test-*` workspaces; cleanup never clears the emulator globally or resets the normal demo.

## Architecture and domain boundaries

```mermaid
flowchart TD
  UI[React routes and workspace provider] --> Client[Typed API client]
  Client --> API[FastAPI /api/v1]
  API --> Guard[Local Host / Origin / body boundaries]
  API --> Ledger[LedgerService]
  Ledger --> Repo[Repository.run callback]
  Repo --> DB[(Anonymous local Firestore Emulator)]
  API --> Regulatory[Deterministic versioned RBI engine]
  Regulatory --> Catalog[Reviewed rules and official source metadata]
  API --> OCR[Disposable image / OCR worker]
  API --> Assistant[AssistantService]
  Assistant --> Index[Local CPU embeddings / normalized FAISS search]
  Assistant -. consented canonical public context .-> Gemini[Optional free-tier Gemini]
  API --> Sandbox[Separate Test payment service]
  Sandbox --> Intent[Persist intent and reservation]
  Intent -. outside transaction callback .-> Provider[Razorpay Test API]
  API --> Analytics[Independent offline analytics service]
  ETL[Explicit pinned PhonePe ETL] --> Snapshot[Validated Decimal JSON / hashes / license]
  Snapshot --> Analytics
```

The frontend contains presentation and interaction state, not a second financial ledger. `WorkspaceProvider` fetches a consistent backend snapshot and refreshes it after mutations. Page-level search/filter requests can be cancelled. `src/lib/api.ts` handles URLs, deadlines, typed failures and common requests; separate service adapters map domain responses. React Router owns navigation. Vite deduplicates/prebundles React to preserve the earlier blank-screen fix.

FastAPI routers validate HTTP contracts; services enforce business rules; repository adapters own persistence. Pydantic rejects extra fields, invalid money and unsupported states. Configuration uses backend `.env`, validated local endpoints and `SecretStr`. One Uvicorn worker is intentional. Memory mode is an isolated test option, never an automatic database failure fallback.

Three financial/data scopes remain distinct:

| Scope | Money representation | Authority and meaning |
| --- | --- | --- |
| Internal simulation | Integer paise | Synthetic transactions, debits, refunds, events and disputes owned by FastAPI |
| Razorpay sandbox | Integer paise | Test orders/payments/merchant refunds, verified provider state and explicit evidence labels |
| PhonePe public analytics | Decimal INR strings | Published platform aggregates from one pinned release, not account records or refund/failure evidence |

Regulatory compensation is an educational estimate separate from both principal recovery and merchant refunds. Neither public aggregates nor AI output can create debit facts or eligibility.

## Database schema and consistency

Only project `demo-refundradar`, database `(default)` and an explicit loopback emulator endpoint are accepted. The server SDK uses `AnonymousCredentials`; browser code never accesses Firestore. Root documents are `workspaces/{workspace}`; native default is `demo`, Docker uses `docker-demo` and tests use unique `test-*` IDs.

| Document/collection under workspace | Fields and relationships |
| --- | --- |
| Workspace root | `schema_version=1`, `tick`, `revision`, `synthetic_only`, ordered entity-ID indexes; transaction guard |
| `transactions/{id}` | Reference, merchant, amount/debit paise, method, independent payment status, scenario, date, optional reported time, declared failure facts, timestamps |
| `refunds/{id}` | Transaction ID, amount paise, pending/processing/completed/failed status, expected/completion dates, reference |
| `disputes/{id}` | Transaction ID, reference, reason, open/under-review/resolved/rejected status and timestamps |
| `events/{id}` | Transaction/entity IDs and type, old/new status, timestamp, title and description |
| `operations/{operation_id}` | Canonical request signature, response-model identity and original typed response for idempotent replay |
| `sandbox_orders/{id}` | Separate Test order, provider identity/status, captured/failed payments, merchant refunds, reservations, events and evidence labels |
| `sandbox_operations/{id}` | Durable order/refund intent, operation identity, request signature, reservation/outcome and reconciliation information |
| `sandbox_webhooks/{id}` | Event identity/digest and stored processing result for duplicate/conflict handling |

Dates persist as validated ISO strings, money as integers. Dashboard totals are derived from one detached transactional snapshot. `run(callback)` performs balance checks, state transitions, related writes, events and receipts atomically. Firestore callbacks can replay; no external API call is inside them. An in-process workspace lock reduces local emulator contention while the Firestore guard provides the actual cross-adapter consistency check.

Seeding occurs only for an absent empty workspace. Missing metadata with orphan children or damaged indexes returns a service error; startup never overwrites existing data. Reset preserves operation receipts and requires UI confirmation, but UI confirmation is not authentication. Queries scan the small aggregate in memory and preserve ordered indexes; this is a deliberate portfolio-scale tradeoff, not a scalable indexed ledger. The adapter refuses oversized write sets rather than splitting atomic operations. Completed emulator export/import provides restart persistence; forced termination/power loss is not crash-durable.

## Important algorithms and flows

1. **Idempotency:** operation UUID plus canonical request signature is checked inside the same atomic mutation as the financial state. An identical retry returns the original typed receipt; a changed request using that ID conflicts. Receipts survive reset/restart.
2. **Refund reservation:** pending/processing refunds reserve their paise; completion counts as recovered; failure releases the reservation. New refunds cannot exceed debit minus recovered/reserved money. Payment, refund and dispute state machines are independent.
3. **Regulatory selection:** match verified provision, declared scenario, domestic/customer-fault facts and transaction-date effective interval. Add calendar days in India time. Supported overdue days start after the deadline; a confirmed full reversal bounds accrual. Partial/unknown evidence is withheld for manual review rather than invented. The fixed simulator clock is 20 Dec 2026; screenshot time never changes it.
4. **OCR:** validate actual image content/format/size before decoding, normalize EXIF, preprocess with bounded OpenCV strategies and run Tesseract English in a disposable deadline-bound process. Parse amount/reference/merchant/date/time/method/status into uncertain typed fields. No extraction saves records; explicit review and independently declared outcome/debit facts are required. The worker receives a narrow environment allowlist, not API credentials.
5. **RAG:** explicitly build the pinned safetensors model locally; encode 384-dimensional normalized vectors; search FAISS `IndexFlatIP`; filter reviewed passages by effective date/freshness and score. Store plain JSON vectors/manifests, not uploaded serialized indexes. Unsupported questions abstain. An optional generation request contains only a canonical public topic and reviewed passages. Citation IDs, exact supporting quotation and allowed numeric claims are checked; these checks do not prove semantic entailment. Financial estimates/draft facts remain deterministic and local.
6. **Gateway reliability:** persist intent/reservation before each external POST. Verify callback HMAC and stored order/payment identities, then fetch provider state. Uncertain mutations keep reservations and reconcile by GET; never automatically retry a payment/refund POST. Raw webhook signatures and event digest/identity prevent duplicate or conflicting replay; old events cannot regress a captured payment. Provider refunds never become regulatory compensation.
7. **Public ETL:** fetch explicitly from one pinned official revision, validate source schemas and hashes, parse monetary values with Decimal, normalize state/district/national records and preserve nulls. National sums state maps once; state/district/national levels are never added together. Growth compares actual previous calendar quarter/year, returning null for missing/zero baselines. Small reported district monetary residuals are retained. Runtime requests read the validated offline snapshot only.
8. **CSV:** ledger and public exports retain exact amounts/provenance; unsafe spreadsheet formula prefixes, including whitespace-prefixed formulas, are escaped. Exports represent all matching rows rather than just the visible page.

## Files with significant responsibilities

| File or directory | Responsibility |
| --- | --- |
| `frontend/src/App.tsx` | Route shell, navigation, process status, shared dialogs and route accessibility |
| `frontend/src/hooks/WorkspaceProvider.tsx`, `workspaceContext.ts` | Backend snapshot/mutation coordination |
| `frontend/src/lib/api.ts` | Shared HTTP boundary and public API base URL |
| `frontend/src/pages/*` | Eight implemented page views; an unused unavailable component is retained |
| `frontend/src/components/*` | Native dialogs, transaction/OCR/regulatory forms, tables and charts |
| `frontend/src/services/*` | Typed domain API adapters and scoped export generation |
| `frontend/src/index.css`, `docs/DESIGN.md` | Existing palette, responsive layouts, focus, motion and density rules |
| `backend/app/main.py` | App composition, routers, exception boundary and local middleware |
| `backend/app/core/config.py`, `local_security.py`, `upload_limit.py` | Secret-aware settings, local request guard, sanitized failures and bounded bodies |
| `backend/app/api/v1/*`, `backend/app/models/*` | HTTP endpoints and typed request/response contracts |
| `backend/app/services/ledger.py`, `app/db/*` | Financial state machine, atomic persistence and receipts |
| `backend/app/services/regulatory.py`, `app/regulations/*` | Deterministic sourced calculations and metadata |
| `backend/app/services/ocr*` | Local image processing, field parsing and subprocess isolation |
| `backend/app/services/rag/*` | Corpus, local index, canonical-topic/privacy boundary and Gemini validation |
| `backend/app/services/payments/*` | Test provider client and reliable sandbox lifecycle |
| `backend/app/services/analytics*`, `backend/scripts/ingest_pulse.py` | Offline data engineering and read-only analytics |
| `data/phonepe/*` | Processed public snapshot, manifest and original license |
| `data/samples/*` | Synthetic screenshots, labelled evaluation cases/results and sample-data notes |
| `backend/tests/*`, `frontend/src/*.test.tsx` | Unit, contract, integration and interaction checks |
| `backend/tests/phase10_browser_fixture.py` | Isolated test-only provider fixture; never imported by production |
| `scripts/verify-phase10.mjs`, `scripts/ci-phase10.py` | Isolated emulator export/import, full checks, browser journeys and restart proof |
| `scripts/verify-*-browser.mjs` | Actual rendered workflow checks with explicit mocked/fault-injected evidence |
| `scripts/security_scan.py`, `audit-dependencies.py`, `check-dependency-audits.py` | Redacted source/history scanning and expiring dependency review gate |
| `scripts/check-packaging.mjs` | Official Compose schema and semantic static checks; not runtime verification |
| `compose.yaml`, `docker/*`, component Dockerfiles | Optional nonroot local packaging with separate persistent volumes |
| `.github/workflows/ci.yml` | Prepared credential-free CI checks, immutable actions and synthetic evidence artifacts |
| `AGENTS.md` | Final scope, domain invariants and instructions for future coding agents |

## Phase 10 files created and modified

Created:

- Packaging: `.dockerignore`, `compose.yaml`, `compose.secrets.example.yaml`, `backend/Dockerfile`, `frontend/Dockerfile`, `docker/firestore.Dockerfile`, `docker/firebase.json`, `docker/emulator.mjs`, `docker/nginx.conf`.
- CI/security: `.github/workflows/ci.yml`, `security/reviewed-findings.json`, `backend/app/core/local_security.py`, `backend/tests/test_security.py`.
- Isolated verification: `backend/tests/phase10_browser_fixture.py`, `scripts/ci-phase10.py`, `scripts/verify-phase10.mjs`, `scripts/verify-phase10-browser.mjs`, `scripts/verify-native-smoke.mjs`.
- Auditing: `scripts/security_scan.py`, `scripts/audit-dependencies.py`, `scripts/check-dependency-audits.py`, `scripts/check-packaging.mjs`, `scripts/generate-audit-inventory.py`.
- Documentation: this audit, `docs/DEPENDENCY-INVENTORY.json`, `docs/DOCKER.md`, `docs/DEMO.md`, `docs/screenshots/README.md` and eight screenshot PNGs.

Modified:

- Backend: `app/main.py`, `app/core/config.py`, `app/core/upload_limit.py`, `app/services/ocr.py`, `app/models/system.py`, `app/api/v1/system.py`, `tests/conftest.py`, `tests/test_system.py`.
- Frontend: `src/services/analytics.ts`, `src/analytics.test.tsx` (spreadsheet prefix escaping and regression assertion).
- Existing browser verifiers: OCR, Assistant, sandbox and analytics scripts now support an isolated origin/API/browser channel; obsolete OCR loading assumptions were corrected. They continue to distinguish real local processing from mocked providers.
- Project documentation/configuration: `README.md`, `PROJECT.md`, `ARCHITECTURE.md`, `ROADMAP.md`, `AGENTS.md`, `.gitignore`, root `package.json`, `docs/README.md`, `docs/DESIGN.md`, `frontend/README.md`.

No application dependency version or lockfile was changed. Existing Playwright/Firebase tooling is reused; pip-audit 2.10.1 ran in an isolated tool environment. No Docker/system installation was performed. Generated test artifacts and private baseline/backup data remain ignored.

## Test and evaluation results

| Check | Measured result and scope |
| --- | --- |
| Backend full suite | 320 passed, no skips with isolated emulator, English OCR and restored proof enabled |
| Frontend Vitest/jsdom | 62 passed across six files; interaction tests, not visual proof |
| TypeScript / lint / production build | Passed; production JS approximately 366 kB, 112 kB gzip in this environment |
| Isolated persistence | Real emulator export/stop/import snapshot assertion and new backend-process recovery; not a crash-durability claim |
| Browser workflow | Actual headless Chrome 159.0.8154.108; manual failed debit, RBI result/draft download, dispute transitions, partial/full refunds, real OCR review, local retrieval/citations, mocked Checkout success/failure/refunds/replay, public filters/charts/export/license, injected transport/database failures and recovery |
| Responsive review | Loaded screenshots of all eight routes at 375/768/1440 px; supplementary OCR, Assistant, sandbox and analytics checks at 1024 px; no document overflow or page exceptions |
| Real OCR evaluation | Six synthetic layouts, 43 labelled fields; automatic strategy 35 correct, 8 missing, 0 incorrect (81.40%); no broad real-world accuracy claim |
| Real local retrieval evaluation | Ten answerable and five unsupported cases; Hit@1 0.90, Hit@4/Recall@4 1.00, MRR@4 0.95, abstention 1.00; provenance validation is not semantic proof |
| PhonePe data verification | 2,590 source files and hashes, 35 quarters, 36 states/UTs; 28,700 aggregate rows and 3,884 category rows; byte-identical offline rebuild previously verified in Phase 9 |
| Source precision | 205 state-quarter district monetary residuals greater than INR 0.01 retained; maximum approximately INR 0.304378; counts reconcile exactly |
| Secret scan | No credential findings in scanned source/docs/build/local text artifacts; configured private `.env` excluded deliberately, its values checked for leakage elsewhere; no root Git repository/history existed |
| Dependency scans | Frontend zero findings; root CLI seven moderate affected packages via three advisories; Python one moderate Pillow advisory with no patched release |
| Containers / remote CI | Static configuration validated; actual container and GitHub execution unverified |

Reproduce locally with `npm.cmd run verify:phase10`. Logs/results and screenshots are in ignored `.tools/phase10`, with reused workflow reports under `.tools/phase6-browser`, `.tools/phase7-browser`, `.tools/phase8-browser` and `.tools/phase9`. The normal workspace comparison and backup are local artifacts, not public source. Browser faults are deliberate injections, not claims that an actual bank/provider failed. Clipboard handling uses an isolated stub, never the owner's system clipboard.

The full OCR and retrieval benchmark figures above are retained measured evaluations from Phases 6/7, not newly enlarged Phase 10 benchmarks. Phase 10 reran real engine, human-review/Firestore and local retrieval browser workflows against the unchanged pipelines. Phase 9's raw-source/offline-rebuild evidence is likewise retained separately from the new browser/API regression checks.

## Security review

### Fixed during Phase 10

- Reject untrusted Host headers and unsafe browser Origins before service mutation. CORS alone does not stop a simple cross-origin POST; the explicit Origin check closes that gap. Requests without Origin remain allowed for local scripts/webhooks, so this is not authentication.
- Validate CORS settings as explicit loopback origins without credentials, paths, fragments or invalid ports.
- Bound both declared and streamed mutating request bodies: 256 KiB JSON/webhooks and a bounded multipart envelope around the 4 MiB OCR image limit.
- Strip application/cloud/provider secrets from OCR subprocess environment. Keep file validation, pixel/deadline/concurrency limits and explicit human review.
- Log only the exception class for unexpected failures. An inner ASGI boundary consumes private exceptions before Uvicorn's outer server handler can log their original message. Responses remain generic.
- Escape whitespace-prefixed public-export formulas. Existing ledger CSV protection remains in place.
- Exclude private environment files, model caches, exports and generated artifacts from Git/build contexts; use explicit Docker COPY paths, nonroot runtime users, image digests and a read-only optional runtime secret-file mount.
- Preserve Test-only credentials, constant-time raw signature verification, stored identity checks, atomic reservations/receipts and no unsafe mutation retries.

### Remaining reviewed dependency findings

The root-only Firebase CLI 16.0.1 tree has seven moderately affected packages through three advisories: [glob AbortSignal handling](https://github.com/advisories/GHSA-3g3m-2fjr-6pw4), [minimatch globparts](https://github.com/advisories/GHSA-g3hv-75wg-m249) and [minimatch escape semantics](https://github.com/advisories/GHSA-c859-jr93-m5j4). These are development tooling, outside the frontend build and runtime API images' Python environment. `npm audit fix --dry-run` proposed no compatible changes; the suggested Firebase major downgrade/forced transitive major overrides were not applied. Trusted local project patterns reduce exposure but do not remove the advisories. The emulator container includes this tooling and inherits that reviewed risk.

Pillow 13.0.0 has [CVE-2026-137940 / GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9), concerning integer ImageMath operations on an attacker-controlled TIFF. No patched release was listed during review. This OCR pipeline accepts PNG/JPEG/WebP, rejects TIFF before loading pixels and does not use ImageMath; a benign mode-I TIFF rejection test and the disposable worker bounds cover the actual app boundary. No crash PoC was executed. This is a scoped mitigation, not a declaration that the dependency is vulnerability free.

`security/reviewed-findings.json` expires on **26 January 2027**. The gate rejects new/unreviewed findings, root high/critical findings, changed reviewed package versions, skipped Python dependencies and expired reviews. Refreshing the date without re-auditing is not acceptable. Source scanning is heuristic and cannot prove that no secret exists; binary/model/dependency folders and unavailable Git history are not scanned. `.env` exclusion cannot retroactively remove secrets from a future Git history.

## Visual/accessibility review and limits

Loaded screens retain sentence-case hierarchy, pine/jade/canvas colors, Indian currency formatting and tabular numerals. Tables scroll inside labelled regions, not the document; dialogs contain focus and Escape, charts expose keyboard tooltips/legends and data-table alternatives, reduced-motion preferences disable decorative transitions. The route capture waits for actual workspace/page content rather than accepting a loader screenshot as proof. Public analytics remains available during an injected workspace-only outage.

No major visual rewrite was justified by the final review. Keyboard interactions are exercised in browser scripts and jsdom tests, but there is no claim of complete WCAG compliance: physical mobile devices, assistive screen readers, browser zoom/high-contrast combinations and every provider-hosted screen still require manual review. The enforced API response protections and report-only Nginx CSP have different scopes; the CSP is not yet enforced or container-verified.

## Technical limitations and future improvements

- Local unauthenticated, single-user prototype; no production authorization, tenancy, bank evidence, account access or real funds. Keep all services bound to loopback.
- Aggregate transaction reads and growing receipts limit scale. A production redesign would need bounded indexed queries, archival, authorization and stronger operational controls, without weakening atomic money invariants.
- Emulator persistence depends on completed exports; unexpected shutdown can lose later writes. Container persistence and Linux builds still need execution after Docker becomes available.
- A provider POST with uncertain outcome may need manual reconciliation. Genuine internet webhook delivery was not configured; do not claim end-to-end delivery from a local replay.
- OCR and the small retrieval benchmark do not establish general accuracy. Reviewed catalog paraphrases are not a complete archived legal corpus; source freshness/effective intervals require maintenance.
- Optional generation needs the user's unbilled confirmation and available quota; provider availability/free-tier support may change. No paid model fallback exists. Phase 10 does not consume additional quota.
- Public Pulse categories have counts but no category monetary values; missing values and monetary residuals stay visible. The snapshot covers one restated release, not a live feed or all Indian payments.
- Docker and GitHub configuration are prepared, not remotely executed. A project-wide source license has not been selected by the owner; upstream data/component licenses remain separate.

Future work requires a new explicit scope after owner review. Potential improvements are measured assistive-technology testing, actual container smoke/persistence tests, compatible upstream security updates, a larger independently labelled OCR/RAG evaluation, and bounded repository query design. None is presented as already completed.

## Portfolio and interview preparation

Suggested resume statements, qualified to this project:

- Built a local React/TypeScript and FastAPI payment-dispute prototype with atomic Firestore Emulator persistence, integer-paise refunds and persistent idempotency receipts.
- Implemented a versioned RBI rule engine, local OCR human-review pipeline and privacy-bounded RAG assistant with dated source citations and optional Gemini generation.
- Integrated Razorpay Test Mode using server-side signatures, durable refund reservations, duplicate webhook handling and uncertain-outcome reconciliation; verified genuine Test flows separately from mocks.
- Engineered a pinned PhonePe Pulse ETL with Decimal precision, per-file provenance/license, calendar-based growth and an offline analytics dashboard over 35 quarters.
- Added 382 passing unit/integration/interaction tests and headless browser workflows, local security hardening, container configuration and a prepared credential-free CI workflow. Do not describe unexecuted containers/remote CI as deployed.

Interview questions:

1. Why use integer paise internally but Decimal INR strings for public analytics?
2. How does an idempotency receipt prevent a retry from creating a second refund?
3. Why must external API calls stay outside a replayable Firestore callback?
4. How do you handle an HTTP timeout after a provider may have accepted a refund?
5. Why are payment, refund and dispute statuses independent?
6. What evidence is missing when OCR recognizes “failed” on a screenshot?
7. How do effective intervals, India time and partial reversals affect compensation?
8. What leaves the machine during Gemini generation, and why is raw user text excluded?
9. What do citation validation, Recall@4 and semantic correctness each measure?
10. How can national/state/district aggregates accidentally double-count money?
11. Why does CORS alone not stop every browser-originated mutation?
12. Why does a successful build or a loader screenshot fail to prove the dashboard renders?
13. What is the difference between backend restart persistence, emulator export/import and crash durability?
14. Which parts of Docker/CI/provider verification are actual evidence versus prepared configuration or mocks?
15. What would you redesign first for multiple users or a large ledger?

<!-- GENERATED INVENTORY: the script preserves the narrative above. -->

## Generated API inventory

Generated from FastAPI OpenAPI: **50 application operations**, all prefixed `/api/v1`. Query/path constraints and full Pydantic schemas are available in `/docs` and `/openapi.json`. Standard documentation routes also expose GET `/docs`, `/redoc`, `/openapi.json` and `/docs/oauth2-redirect`. Test-only `_test` fixture controls are absent from the production schema.

| Method | Endpoint | Request body | Successful response | Purpose |
| --- | --- | --- | --- | --- |
| GET | `/api/v1/analytics/metadata` | query/path or none | PublicMetadata | Metadata |
| GET | `/api/v1/analytics/periods` | query/path or none | list[Period] | Periods |
| GET | `/api/v1/analytics/license` | query/path or none | string | License Text |
| GET | `/api/v1/analytics/summary` | query/path or none | Summary | Summary |
| GET | `/api/v1/analytics/trends` | query/path or none | list[Trend] | Trends |
| GET | `/api/v1/analytics/categories` | query/path or none | list[Category] | Categories |
| GET | `/api/v1/analytics/states` | query/path or none | list[Ranking] | States |
| GET | `/api/v1/analytics/districts` | query/path or none | list[Ranking] | Districts |
| GET | `/api/v1/analytics/compare` | query/path or none | Comparison | Compare |
| GET | `/api/v1/sandbox/status` | query/path or none | SandboxStatus | Status |
| GET | `/api/v1/sandbox/orders` | query/path or none | list[SandboxOrderView] | Orders |
| POST | `/api/v1/sandbox/orders` | CreateSandboxOrder | SandboxOrderView | Create |
| GET | `/api/v1/sandbox/orders/{identity}` | query/path or none | SandboxOrderView | Get |
| GET | `/api/v1/sandbox/orders/{identity}/checkout` | query/path or none | CheckoutConfig | Checkout |
| POST | `/api/v1/sandbox/orders/{identity}/verify` | CheckoutVerification | SandboxOrderView | Verify |
| POST | `/api/v1/sandbox/orders/{identity}/sync` | query/path or none | SandboxOrderView | Sync |
| POST | `/api/v1/sandbox/orders/{identity}/refunds` | CreateSandboxRefund | SandboxOrderView | Refund |
| POST | `/api/v1/sandbox/webhooks/razorpay` | query/path or none | SandboxOrderView | Provider Event |
| POST | `/api/v1/sandbox/webhooks/replay` | query/path or none | SandboxOrderView | Local Replay |
| GET | `/api/v1/health` | query/path or none | HealthResponse | Health |
| GET | `/api/v1/info` | query/path or none | InfoResponse | Info |
| GET | `/api/v1/storage` | query/path or none | StorageResponse | Storage |
| GET | `/api/v1/transactions` | query/path or none | TransactionPage | Transactions |
| POST | `/api/v1/transactions` | CreateTransaction | TransactionView | Create Transaction |
| GET | `/api/v1/transactions/export.csv` | query/path or none | JSON | Export Transactions |
| GET | `/api/v1/transactions/{transaction_id}` | query/path or none | TransactionView | Transaction |
| GET | `/api/v1/transactions/{transaction_id}/events` | query/path or none | list[TransactionEvent] | Events |
| POST | `/api/v1/transactions/{transaction_id}/refunds` | CreateRefund | Refund | Create Refund |
| GET | `/api/v1/refunds` | query/path or none | list[Refund] | Refunds |
| GET | `/api/v1/refunds/{refund_id}` | query/path or none | Refund | Refund |
| POST | `/api/v1/refunds/{refund_id}/transitions` | TransitionRefund | Refund | Transition Refund |
| GET | `/api/v1/disputes` | query/path or none | list[Dispute] | Disputes |
| GET | `/api/v1/disputes/{dispute_id}` | query/path or none | Dispute | Dispute |
| POST | `/api/v1/transactions/{transaction_id}/disputes` | CreateDispute | Dispute | Create Dispute |
| POST | `/api/v1/disputes/{dispute_id}/transitions` | TransitionDispute | Dispute | Transition Dispute |
| GET | `/api/v1/dashboard` | query/path or none | Dashboard | Dashboard |
| GET | `/api/v1/workspace` | query/path or none | WorkspaceSnapshot | Workspace |
| POST | `/api/v1/demo/reset` | ResetDemo | WorkspaceSnapshot | Reset |
| GET | `/api/v1/ocr/status` | query/path or none | OCRStatus | Status |
| POST | `/api/v1/ocr/extract` | Body_extract_api_v1_ocr_extract_post | OCRResult | Extract |
| GET | `/api/v1/regulatory/rules` | query/path or none | list[RegulatoryRule] | Rules |
| GET | `/api/v1/regulatory/sources` | query/path or none | list[RuleSource] | Sources |
| GET | `/api/v1/regulatory/sources/{source_id}` | query/path or none | RuleSource | Source |
| POST | `/api/v1/regulatory/evaluate` | EvaluationInput | EvaluationResult | Evaluate |
| POST | `/api/v1/regulatory/compensation` | EvaluationInput | EvaluationResult | Compensation |
| GET | `/api/v1/regulatory/transactions/{transaction_id}/evaluation` | query/path or none | EvaluationResult | Transaction Evaluation |
| POST | `/api/v1/regulatory/transactions/{transaction_id}/complaint-draft` | DraftRequest | ComplaintDraft | Draft |
| POST | `/api/v1/regulatory/escalation` | EscalationInput | EscalationResult | Escalation |
| GET | `/api/v1/assistant/status` | query/path or none | AssistantStatus | Status |
| POST | `/api/v1/assistant/ask` | AskRequest | AssistantAnswer | Ask |

## Generated technology/dependency inventory

Runtime foundations: Python 3.14.3, Node 24.14.1, npm 11.11.0, Java 25.0.1, Git 2.52.0.windows.1, Tesseract 5.5.6.20261219 with English traineddata, Firestore Emulator 1.23.0 and Emulator UI 1.15.1. The Linux image and CI targets use CPU Torch explicitly; containers are not locally executed.

All direct JavaScript dependencies are listed below. [DEPENDENCY-INVENTORY.json](DEPENDENCY-INVENTORY.json) contains every locked transitive/optional JavaScript package path/version as well as Python pins. Lockfiles remain authoritative; optional packages for other operating systems need not be installed locally. No production dependency was added during Phase 10. The isolated audit tool is pip-audit 2.10.1.

| Scope | Package | Locked version | Category |
| --- | --- | --- | --- |
| root | `firebase-tools` | 16.0.1 | devDependencies |
| root | `playwright` | 1.66.1 | devDependencies |
| frontend | `@tailwindcss/vite` | 4.3.5 | dependencies |
| frontend | `lucide-react` | 1.94.0 | dependencies |
| frontend | `react` | 19.3.1 | dependencies |
| frontend | `react-dom` | 19.3.1 | dependencies |
| frontend | `react-router-dom` | 7.18.8 | dependencies |
| frontend | `tailwindcss` | 4.3.5 | dependencies |
| frontend | `@testing-library/react` | 16.3.3 | devDependencies |
| frontend | `@testing-library/user-event` | 14.6.15 | devDependencies |
| frontend | `@types/node` | 26.6.12 | devDependencies |
| frontend | `@types/react` | 19.3.4 | devDependencies |
| frontend | `@types/react-dom` | 19.3.0 | devDependencies |
| frontend | `@vitejs/plugin-react` | 6.3.1 | devDependencies |
| frontend | `jsdom` | 29.1.1 | devDependencies |
| frontend | `oxlint` | 1.98.0 | devDependencies |
| frontend | `typescript` | 7.0.2 | devDependencies |
| frontend | `vite` | 8.4.4 | devDependencies |
| frontend | `vitest` | 5.1.2 | devDependencies |

All **85** locked Python packages:

| Package | Version |
| --- | --- |
| `annotated-doc` | 0.0.7 |
| `annotated-types` | 0.8.0 |
| `anyio` | 4.16.0 |
| `certifi` | 2026.11.20 |
| `cffi` | 2.1.1 |
| `charset-normalizer` | 3.5.3 |
| `click` | 8.5.1 |
| `cloudpickle` | 3.1.3 |
| `colorama` | 0.4.6 |
| `cryptography` | 51.0.1 |
| `distro` | 1.9.0 |
| `faiss-cpu` | 1.16.1 |
| `fastapi` | 0.168.3 |
| `filelock` | 4.7.0 |
| `fsspec` | 2026.9.0 |
| `google-api-core` | 2.46.2 |
| `google-auth` | 2.63.7 |
| `google-cloud-core` | 2.9.2 |
| `google-cloud-firestore` | 2.34.3 |
| `google-genai` | 3.12.0 |
| `googleapis-common-protos` | 1.76.0 |
| `grpcio` | 1.86.1 |
| `grpcio-status` | 1.86.1 |
| `h11` | 0.16.0 |
| `hf-xet` | 1.8.2 |
| `httpcore2` | 2.18.1 |
| `httpx2` | 2.18.1 |
| `huggingface-hub` | 2.8.0 |
| `idna` | 3.22 |
| `iniconfig` | 2.3.1 |
| `jinja2` | 3.1.6 |
| `joblib` | 1.6.0 |
| `kernels` | 0.19.3 |
| `markdown-it-py` | 4.4.0 |
| `markupsafe` | 3.0.4 |
| `mdurl` | 0.1.2 |
| `mpmath` | 1.3.0 |
| `narwhals` | 2.31.0 |
| `networkx` | 3.7 |
| `numpy` | 2.5.5 |
| `opencv-python-headless` | 5.1.0.95 |
| `opentelemetry-api` | 1.46.2 |
| `packaging` | 26.4 |
| `pillow` | 13.0.0 |
| `pluggy` | 1.7.0 |
| `proto-plus` | 1.29.0 |
| `protobuf` | 7.37.1 |
| `pyasn1` | 0.6.5 |
| `pyasn1-modules` | 0.4.2 |
| `pycparser` | 3.12 |
| `pydantic` | 2.14.4 |
| `pydantic-core` | 2.50.5 |
| `pydantic-settings` | 2.16.4 |
| `pygments` | 2.21.0 |
| `pytesseract` | 0.3.13 |
| `pytest` | 9.2.0 |
| `python-dotenv` | 1.2.4 |
| `python-multipart` | 0.0.37 |
| `pyyaml` | 6.0.5 |
| `regex` | 2026.12.28 |
| `requests` | 2.34.2 |
| `rich` | 15.0.0 |
| `safetensors` | 0.8.0 |
| `scikit-learn` | 1.10.0 |
| `scipy` | 1.18.1 |
| `sentence-transformers` | 6.3.0 |
| `setuptools` | 84.2.1 |
| `shellingham` | 1.5.4 |
| `sniffio` | 1.3.1 |
| `starlette` | 1.11.2 |
| `sympy` | 1.14.0 |
| `tenacity` | 9.1.4 |
| `threadpoolctl` | 3.8.0 |
| `tokenizers` | 0.23.3 |
| `tomlkit` | 0.15.3 |
| `torch` | 2.16.0 |
| `tqdm` | 4.70.2 |
| `transformers` | 5.27.1 |
| `truststore` | 0.10.5 |
| `typer` | 0.30.1 |
| `typing-extensions` | 4.16.0 |
| `typing-inspection` | 0.4.5 |
| `urllib3` | 2.8.1 |
| `uvicorn` | 0.58.0 |
| `websockets` | 17.4 |

## Complete filtered project file tree

**220 files** below. The tree includes source, lockfiles, public samples, documentation and configuration. Deliberately excluded: private `.env`/keys, installed dependencies, virtual environments, model caches, generated build/cache files, logs, temporary exports, emulator backups and `.tools` verification artifacts. Those local/generated directories are described above and are not distributable source. Rebuild this inventory with `backend/.venv/Scripts/python.exe scripts/generate-audit-inventory.py` after changing project files.

```text
refund radar/
|-- .dockerignore
|-- .firebaserc
|-- .github/
|   `-- workflows/
|       `-- ci.yml
|-- .gitignore
|-- AGENTS.md
|-- ARCHITECTURE.md
|-- PROJECT.md
|-- README.md
|-- ROADMAP.md
|-- backend/
|   |-- .env.example
|   |-- Dockerfile
|   |-- app/
|   |   |-- __init__.py
|   |   |-- api/
|   |   |   |-- __init__.py
|   |   |   `-- v1/
|   |   |       |-- __init__.py
|   |   |       |-- analytics.py
|   |   |       |-- assistant.py
|   |   |       |-- ledger.py
|   |   |       |-- ocr.py
|   |   |       |-- regulatory.py
|   |   |       |-- sandbox.py
|   |   |       `-- system.py
|   |   |-- core/
|   |   |   |-- __init__.py
|   |   |   |-- clock.py
|   |   |   |-- config.py
|   |   |   |-- local_security.py
|   |   |   `-- upload_limit.py
|   |   |-- db/
|   |   |   |-- __init__.py
|   |   |   |-- firestore.py
|   |   |   `-- repository.py
|   |   |-- main.py
|   |   |-- models/
|   |   |   |-- __init__.py
|   |   |   |-- analytics.py
|   |   |   |-- assistant.py
|   |   |   |-- ledger.py
|   |   |   |-- ocr.py
|   |   |   |-- regulatory.py
|   |   |   |-- sandbox.py
|   |   |   `-- system.py
|   |   |-- regulations/
|   |   |   `-- rules.json
|   |   `-- services/
|   |       |-- __init__.py
|   |       |-- analytics.py
|   |       |-- analytics_ingestion.py
|   |       |-- errors.py
|   |       |-- ledger.py
|   |       |-- ocr.py
|   |       |-- ocr_parser.py
|   |       |-- ocr_pipeline.py
|   |       |-- ocr_worker.py
|   |       |-- payments/
|   |       |   |-- razorpay.py
|   |       |   `-- sandbox.py
|   |       |-- rag/
|   |       |   |-- assistant.py
|   |       |   |-- gemini.py
|   |       |   |-- index.py
|   |       |   `-- knowledge.py
|   |       |-- regulatory.py
|   |       `-- seed.py
|   |-- pyproject.toml
|   |-- requirements.in
|   |-- requirements.txt
|   |-- scripts/
|   |   |-- build_rag.py
|   |   |-- evaluate_ocr.py
|   |   |-- evaluate_rag.py
|   |   |-- ingest_pulse.py
|   |   |-- replay_sandbox_webhook.py
|   |   |-- verify_gemini.py
|   |   |-- verify_pulse_sources.py
|   |   `-- verify_sandbox_records.py
|   `-- tests/
|       |-- conftest.py
|       |-- fake_razorpay.py
|       |-- phase10_browser_fixture.py
|       |-- sandbox_browser_fixture.py
|       |-- test_analytics.py
|       |-- test_assistant.py
|       |-- test_emulator_restore.py
|       |-- test_ledger.py
|       |-- test_ocr.py
|       |-- test_regulatory.py
|       |-- test_repository_contract.py
|       |-- test_sandbox.py
|       |-- test_security.py
|       `-- test_system.py
|-- compose.secrets.example.yaml
|-- compose.yaml
|-- data/
|   |-- phonepe/
|   |   |-- LICENSE
|   |   |-- README.md
|   |   |-- manifest.json
|   |   `-- pulse.json
|   `-- samples/
|       |-- README.md
|       |-- ocr/
|       |   |-- blurry.png
|       |   |-- card-payment.jpg
|       |   |-- evaluation.json
|       |   |-- failed-upi.png
|       |   |-- generate.py
|       |   |-- invalid-image.png
|       |   |-- labels.json
|       |   |-- low-contrast.webp
|       |   |-- missing-details.png
|       |   `-- successful-upi.png
|       `-- rag/
|           |-- evaluation-cases.json
|           `-- evaluation.json
|-- docker/
|   |-- emulator.mjs
|   |-- firebase.json
|   |-- firestore.Dockerfile
|   `-- nginx.conf
|-- docs/
|   |-- AI-RAG.md
|   |-- BLANK-SCREEN-FIX.md
|   |-- COMMANDS.md
|   |-- DEMO.md
|   |-- DEPENDENCY-INVENTORY.json
|   |-- DESIGN.md
|   |-- DOCKER.md
|   |-- FINAL-TECHNICAL-AUDIT.md
|   |-- FIRESTORE.md
|   |-- FRONTEND-AUDIT.md
|   |-- OCR-PIPELINE.md
|   |-- PAYMENT-ANALYTICS.md
|   |-- PHASE2.md
|   |-- PHASE3.md
|   |-- PHASE4-VERIFICATION.md
|   |-- RAZORPAY-SANDBOX.md
|   |-- RBI-RULE-ENGINE.md
|   |-- README.md
|   |-- VERIFICATION.md
|   |-- phase3-http-verification.json
|   |-- regulatory/
|   |   |-- README.md
|   |   `-- sources.json
|   `-- screenshots/
|       |-- README.md
|       |-- analytics.png
|       |-- assistant.png
|       |-- disputes.png
|       |-- overview.png
|       |-- refunds.png
|       |-- sandbox.png
|       |-- settings.png
|       `-- transactions.png
|-- firebase.json
|-- firestore.indexes.json
|-- firestore.rules
|-- frontend/
|   |-- .env.example
|   |-- .gitignore
|   |-- .oxlintrc.json
|   |-- Dockerfile
|   |-- README.md
|   |-- index.html
|   |-- package-lock.json
|   |-- package.json
|   |-- public/
|   |   `-- favicon.svg
|   |-- src/
|   |   |-- App.tsx
|   |   |-- analytics.test.tsx
|   |   |-- assistant.test.tsx
|   |   |-- components/
|   |   |   |-- AnalyticsChart.tsx
|   |   |   |-- EscalationAssessment.tsx
|   |   |   |-- NewTransaction.tsx
|   |   |   |-- RegulatoryAssessment.tsx
|   |   |   |-- RegulatoryCalculator.tsx
|   |   |   |-- RegulatoryResult.tsx
|   |   |   |-- RenderErrorBoundary.tsx
|   |   |   |-- ScreenshotUpload.tsx
|   |   |   |-- TransactionDetails.tsx
|   |   |   |-- TransactionTable.tsx
|   |   |   `-- UI.tsx
|   |   |-- hooks/
|   |   |   |-- WorkspaceProvider.tsx
|   |   |   |-- useHealth.ts
|   |   |   |-- useOperationId.ts
|   |   |   |-- useWorkspace.ts
|   |   |   `-- workspaceContext.ts
|   |   |-- index.css
|   |   |-- lib/
|   |   |   |-- api.ts
|   |   |   `-- razorpayCheckout.ts
|   |   |-- main.tsx
|   |   |-- models/
|   |   |   |-- analytics.ts
|   |   |   |-- assistant.ts
|   |   |   |-- ocr.ts
|   |   |   |-- regulatory.ts
|   |   |   |-- sandbox.ts
|   |   |   `-- transaction.ts
|   |   |-- ocr.test.tsx
|   |   |-- pages/
|   |   |   |-- Analytics.tsx
|   |   |   |-- Assistant.tsx
|   |   |   |-- Disputes.tsx
|   |   |   |-- Overview.tsx
|   |   |   |-- Refunds.tsx
|   |   |   |-- Sandbox.tsx
|   |   |   |-- Settings.tsx
|   |   |   |-- Transactions.tsx
|   |   |   `-- Unavailable.tsx
|   |   |-- regulatory.test.tsx
|   |   |-- sandbox.test.tsx
|   |   |-- services/
|   |   |   |-- analytics.ts
|   |   |   |-- regulatory.ts
|   |   |   |-- storage.ts
|   |   |   `-- transactions.ts
|   |   |-- test/
|   |   |   `-- fixtures/
|   |   |       |-- regulatory.json
|   |   |       `-- workspace.json
|   |   |-- utils/
|   |   |   |-- finance.ts
|   |   |   `-- regulatory.ts
|   |   `-- workspace.test.tsx
|   |-- tsconfig.app.json
|   |-- tsconfig.json
|   |-- tsconfig.node.json
|   `-- vite.config.ts
|-- package-lock.json
|-- package.json
|-- scripts/
|   |-- audit-dependencies.py
|   |-- check-dependency-audits.py
|   |-- check-packaging.mjs
|   |-- ci-phase10.py
|   |-- emulators.mjs
|   |-- generate-audit-inventory.py
|   |-- security_scan.py
|   |-- verify-analytics-browser.mjs
|   |-- verify-assistant-browser.mjs
|   |-- verify-assistant-live.mjs
|   |-- verify-native-smoke.mjs
|   |-- verify-ocr-browser.mjs
|   |-- verify-phase10-browser.mjs
|   |-- verify-phase10.mjs
|   |-- verify-sandbox-browser.mjs
|   `-- verify-sandbox-live.mjs
`-- security/
    `-- reviewed-findings.json
```
