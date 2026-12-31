# Phase 12 — hosting readiness and security

Implemented and verified locally on 28 December 2026. This report supersedes the historical “no authentication” description for the new opt-in authenticated modes. Native Windows development remains available. **No cloud resources, billing, public deployment, migration, Git commit/push or real-money payment occurred.**

## Delivery and boundaries

Firebase email/password registration, login, password recovery, logout, session restoration and protected application views are implemented. Added frontend Firebase 13.5.1 and backend firebase-admin 7.8.0 with synchronized dependency locks. Firebase ID tokens select private user workspaces on the backend. Separate cloud Firestore configuration and a full-feature Linux backend container are prepared. Hosting configuration fails closed when authentication/project/host settings are incomplete or contradictory.

The native demo deliberately remains on `http://localhost:5173` and `http://localhost:8000`. The opt-in authenticated environment runs at **http://127.0.0.1:5174/register**, with API **http://127.0.0.1:8012**. Both use the existing Firestore Emulator on 8080; authenticated tests/development use separate `test-*` workspaces. The Auth Emulator listens on 9099. All these services were left running.

The original workspace and sandbox API response fingerprints match the pre-change baseline after backend restart: **15 original transactions and five original sandbox orders remain unchanged**. No existing records were assigned to a new account. Private accounts start empty; an authorized administrator may explicitly restore synthetic samples into their own workspace.

## Authentication architecture

`frontend/src/lib/auth.ts` initializes the official Firebase JavaScript SDK only in explicit `emulator` or `firebase` modes. `local` preserves native behavior. Unknown modes and incomplete hosted settings produce a visible configuration-error screen without mounting workspace components. Vercel builds additionally require hosted authentication, public Firebase configuration and an HTTPS API URL.

`SessionProvider` observes ID-token changes. `RequireSession` protects all eight workspace routes and provides `/login` and `/register` views. Signing out or changing UID unmounts the previous workspace tree, removing transactions, dialogs, assistant state and selected sandbox records from the rendered interface. Session persistence uses Firebase's browser-session persistence; tokens are not copied into application-managed localStorage or reports. The Firebase SDK handles refresh. API 401s and invalid/revoked SDK sessions sign out and show recovery guidance; offline errors preserve form input. Password recovery is available before login and in account settings.

`frontend/src/lib/api.ts` obtains a current Firebase ID token immediately before a request and sends `Authorization: Bearer …`. Passwords go directly to Firebase Auth or its local emulator, not through FastAPI. The frontend still does not access Firestore directly. Firebase's web API key is public project configuration; it must never be confused with the private Gemini API key.

`backend/app/core/auth.py::FirebaseVerifier` uses **firebase-admin 7.8.0** with `verify_id_token(check_revoked=True, clock_skew_seconds=0)`. The SDK verifies hosted token signatures, audience/issuer and account revocation/disabled status. An additional timestamp check enforces expiry in the emulator too: the Admin SDK intentionally skips its usual timestamp verification for unsigned emulator tokens. Emulator mode explicitly supplies anonymous credentials and a loopback endpoint; it does not discover production credentials. Hosted mode rejects emulator environment variables, including changes made after verifier construction.

`AuthBoundary` verifies credentials before private routes and stores an immutable `Principal` in a request `ContextVar`. That context propagates into FastAPI's synchronous thread pool and is reset after the response. Missing/invalid/expired credentials return sanitized 401 responses with `WWW-Authenticate: Bearer`. Authenticated responses use `Cache-Control: no-store`.

Public API exceptions are health, info and public analytics. The Razorpay provider webhook authenticates its raw body separately. `/api/v1/account` is the one new API operation: it reports the current caller's mode, UID and admin permission. The former 50 operations remain, giving **51 production operations**. Interactive API documentation is also behind the authenticated boundary in authenticated modes.

Official documentation checked before implementing provider integration: [Firebase web setup](https://firebase.google.com/docs/web/setup), [password authentication](https://firebase.google.com/docs/auth/web/password-auth), [Admin ID-token verification](https://firebase.google.com/docs/auth/admin/verify-id-tokens), [Auth Emulator connection and unsigned-token behavior](https://firebase.google.com/docs/emulator-suite/connect_auth), [custom claims](https://firebase.google.com/docs/auth/admin/custom-claims).

## Isolation and persistence

`backend/app/db/scoped.py::UserRepository` implements the existing `run(callback)` / `unit_of_work()` contract. Services retain their atomic balance, event, lifecycle and idempotency logic; they receive this proxy instead of an unrestricted shared repository.

The workspace document ID is `u-` plus SHA-256 of the **verified UID**. Test mode prepends `test-`. Root metadata records `owner_uid`; every subsequent read verifies it. Transactions, refunds, disputes, events, receipts and sandbox records inherit ownership from their workspace path. The API never accepts a client-selected owner/workspace as authority. Request payload extras remain rejected by domain schemas. Hashing creates a stable document ID; authorization comes from verified identity and ownership checks, not secrecy of that ID.

Consequently, transaction reads/exports, refund/dispute transitions, regulatory assessments, complaint drafts and AI transaction context all resolve inside the current user's repository. Missing foreign IDs return the same not-found behavior as unknown IDs. Admin permission does not bypass workspace ownership. Equal operation UUIDs in different accounts have separate receipts and cannot replay another account's result. Concurrent-request tests check context separation.

`FirestoreLedgerRepository` keeps its emulator mode with explicit loopback `demo-refundradar` and anonymous credentials. New `storage_mode=cloud` requires `auth_mode=firebase`, an explicit real matching Auth/Firestore project, HTTPS origins and exact allowed hosts. It uses server **Application Default Credentials**, with no memory fallback. Cloud repositories require server-derived ownership. Cloud RPC deadlines are 10 seconds rather than the emulator's two seconds. No cloud connection or credential provisioning was performed.

Cloud Run should use an attached least-privilege service account, with Firestore data access and the Firebase Auth user-read permission needed for revocation checks. Keep browser Firestore rules deny-all for this API-only architecture: server SDKs bypass Security Rules, so IAM and backend authorization are essential. [Server Firestore libraries/IAM](https://firebase.google.com/docs/firestore/client/libraries), [Firestore IAM](https://firebase.google.com/docs/firestore/security/iam).

The existing native demo is not migrated or reseeded. Existing owned workspaces are never overwritten at startup. Authenticated memory storage is available only for tests. Aggregate reads and ordered metadata arrays remain prototype scaling limitations; they were not replaced with a speculative database redesign.

### Razorpay owner routing

Test order and refund receipts include a namespace derived from verified UID and operation UUID. This prevents cross-account reuse of provider idempotency identities. `register_order()` persists a receipt-to-owner route in server-only `sandbox_routes` **after atomic intent reservation and before external order POST**, outside replayable callbacks.

The provider webhook verifies raw-body HMAC before parsing, database routing or provider requests. It fetches provider order/receipt information, resolves the durable owner route and enters that user's context. Existing stored-order binding, provider reconciliation, raw signatures, duplicate-event receipts and monotonic payment/refund logic still apply. This also supports reconciliation after an uncertain create response because owner routing predates the external POST. No unverified payload-supplied UID is trusted.

Native local replay remains available. In authenticated modes, reset and replay require a verified boolean `refundradar_admin` custom claim and still operate only on that account. Registration cannot grant this claim. No cloud admin claims were provisioned. Existing genuine Test records remain in the native demo and are not automatically exposed through authenticated webhooks.

## Request protection and privacy

Exact CORS origins, allowed hosts and mutating-origin checks remain. Hosted origins require HTTPS; `Authorization` is permitted in preflight. Local modes retain loopback hosts/origins. Recognized hosting environments refuse native unauthenticated configuration. CORS/Host checks complement authentication; they are not treated as credentials.

Default limits are 120 authenticated requests/minute and six expensive requests/minute/user, with a conservative socket-peer admission cap. IP/UID counters are bounded in-process; forwarded headers are not trusted as client identity. Authenticated Firestore modes additionally use transactional `request_quotas` documents for shared mutation, expensive-operation and global expensive-operation caps. These documents reuse fixed keys/windows rather than growing one document per request. Requests fail closed if quota storage is unavailable. These quota checks add database reads/writes.

Consented generation also reserves shared caps of **three/minute and twenty/UTC day**. If its quota check fails or is exhausted, the assistant returns labelled local evidence. Existing per-process Gemini limits remain, and can be stricter. General public GET/IP admission counters remain per instance; public abuse protection and fleet capacity still need staging review. This is not a distributed DDoS defense or a spending cap.

Existing body limits remain: approximately 4 MiB plus bounded multipart overhead for OCR, 256 KiB for other mutations, and the webhook's own limit. OCR still uses a restricted environment and bounded disposable processes; images/text are not saved automatically. Recognition is a reviewed draft, not proof of debit. Gemini still receives only consented canonical public context, never raw questions/history/OCR/ledger details. Provider secrets stay backend-only, Razorpay rejects live keys, and no paid fallback was added. No secrets were changed or displayed.

## Deployment preparation

### Vercel frontend

`frontend/vercel.json` prepares the Vite build, `dist` output, SPA deep-link rewrite and response headers. Set the Vercel project root to `frontend`. Set public frontend variables to actual approved values:

```dotenv
VITE_AUTH_MODE=firebase
VITE_API_BASE_URL=https://YOUR_API_HOST/api/v1
VITE_FIREBASE_PROJECT_ID=YOUR_FIREBASE_PROJECT
VITE_FIREBASE_API_KEY=YOUR_PUBLIC_FIREBASE_WEB_KEY
VITE_FIREBASE_AUTH_DOMAIN=YOUR_FIREBASE_AUTH_DOMAIN
```

These placeholders are not credentials or a deployable configuration. Never put Gemini, Razorpay secrets or service-account material in `VITE_` settings. The configuration uses a direct HTTPS backend URL, not a presumed `/api` proxy. [Vite deployment and SPA routing](https://vercel.com/docs/frameworks/frontend/vite).

### Cloud Run backend

`backend/Dockerfile` retains a pinned Linux x86-64 Python base and nonroot runtime. It installs CPU PyTorch, the new production-only runtime lock, Tesseract English, OpenCV/FAISS dependencies and analytics data. The build explicitly downloads the already pinned public safetensors embedding model and builds its validated index; runtime does not download models. `backend/scripts/serve.py` imports the backend from a stable path, listens on `0.0.0.0:$PORT` and uses one Uvicorn worker.

`deploy/cloud-run.service.example.yaml` is a review template: 1 vCPU, 2 GiB, concurrency 1, minimum zero / maximum two instances, 60-second request timeout and a TCP startup probe. Replace every placeholder, configure the real API host before public traffic, and use attached identity/ADC. Do not set `FIRESTORE_EMULATOR_HOST` or `FIREBASE_AUTH_EMULATOR_HOST`. Configure optional Test/Gemini credentials through approved backend secret storage only. Enabled flags default off until explicitly configured; the features remain implemented.

When Linux container tools become available, the local build command from the repository root is:

```powershell
docker build --platform linux/amd64 -f backend/Dockerfile -t refundradar-backend:phase12 .
docker image inspect refundradar-backend:phase12 --format '{{.Size}}'
```

These commands were **not run**: Docker is unavailable and no system software was installed. A native app build is not proof of a working Linux image. [Cloud Run container contract and PORT](https://docs.cloud.google.com/run/docs/container-contract).

### Actual size and memory measurements

Ignored `.tools/phase12/packaging.json` reuses the 81 unchanged Phase 11 wheel measurements and measures 12 new runtime packages from official wheel ZIP metadata. No full Torch redownload was needed.

| Measurement | Actual result and limit |
| --- | --- |
| Runtime-only Linux dependency set | 93 packages; 1,501,466,497 uncompressed wheel-entry bytes |
| Backend source | 221,761 bytes, excluding caches |
| Model + index + analytics | Existing pinned 91,567,913 + 206,179 + 10,134,931 bytes |
| Linux component subtotal | **1,603,597,281 bytes**, before Linux Tesseract/base image/bootstrap/bytecode and copied setup/sample assets; not a built image size |
| Final frontend build | **501,793 bytes** total |
| Windows authenticated app construction | **0.954 s**, about 83.3 MiB RSS |
| First real verified emulator request | **1.461 s cumulative**, about 112.7 MiB RSS |
| Loaded real RAG + analytics | **11.280 s cumulative**, about 674.3 MiB RSS |
| Real authenticated OCR completed | **12.415 s cumulative**, main process about 674.4 MiB RSS |
| Sampled whole workload tree peak | **835,047,424 bytes RSS (~796.4 MiB)**; 977,928,192 bytes private commit (~932.6 MiB) |

The fresh Windows profile used real Auth/Firestore emulators, real CPU embeddings and real OCR. Whole-tree sampling includes owned Python/Tesseract/launcher processes at approximately 20 ms intervals. It is not worst-case concurrent upload testing. Timing starts after measurement helpers load and is not Cloud Run listener readiness or a hosted cold-start benchmark. Linux runtime memory/startup and actual container size remain unverified. Start with 2 GiB and validate headroom; 512 MB services remain unsuitable for the full backend.

## Actual verification results

| Check | Executed result |
| --- | --- |
| Full isolated backend suite | **336 passed**, including actual emulator export/stop/import proof |
| Final targeted authentication suite | **16 passed**, rerun after explicit anonymous emulator credentials were added; final auth + repository contract check **36 passed** |
| Final frontend suite | **71 passed across eight files** |
| TypeScript / lint / production build | Passed; final lint reported no warnings |
| Real Auth Emulator integration | Two synthetic users registered and logged in; expired/wrong-audience/wrong-issuer/disabled credentials rejected; owner-metadata mismatch denied |
| Authorization tests | Foreign transaction/refund/dispute/complaint/AI/sandbox access denied; receipt separation, concurrent identities, admin gates, CORS and rate limits passed |
| Shared quota test | Independent repository instances observe the same Firestore limit |
| Authenticated headless browser | Registration/login/logout/account switch, protected redirect and injected API-401 recovery passed; real OCR/RAG passed |
| Rendered layout | Login/registration and all eight authenticated views captured at 375/768/1440px; no document overflow, page errors or unexpected failed requests |
| Existing feature browser runner | Manual lifecycle/regulatory assessment, OCR review/save, local RAG/citations/drafts, Test payment success/failure/refunds/replay and real analytics/outage recovery passed |
| Native read-only smoke after restart | All eight routes rendered; original workspace/sandbox responses unchanged |
| Dependency audits | Frontend zero findings; root seven moderate findings across three previously reviewed advisories; one previously reviewed Pillow finding |
| Secret scan | 3,174 text artifacts scanned, zero findings; no root Git repository/history to inspect |

The full feature runner uses **mocked Gemini/provider behavior where applicable**, real local retrieval/OCR and real emulator persistence. There were **zero new genuine Gemini/Razorpay network calls** in Phase 12. Earlier genuine provider evidence remains in the Phase 7/8 guides. No claim of cloud, production token/account, internet webhook or Linux container verification is made.

Fresh dependency-policy validation passed with the existing review expiry **26 January 2027**. Remaining advisories are `GHSA-3g3m-2fjr-6pw4`, `GHSA-g3hv-75wg-m249`, `GHSA-c859-jr93-m5j4` in local Firebase CLI tooling, and Pillow `CVE-2026-137940` / `GHSA-rr9w-vmjp-9cg9`. Existing TIFF rejection/ImageMath exclusion/process bounds mitigate the reviewed Pillow scope; dependencies are not claimed vulnerability-free. Review these again before public release.

### Repeat verification on Windows

With Firestore and Auth emulators running, from the repository root:

```powershell
$env:REFUNDRADAR_TEST_AUTH_EMULATOR = '127.0.0.1:9099'
$env:REFUNDRADAR_TEST_EMULATOR = '127.0.0.1:8080'
backend/.venv/Scripts/python.exe -m pytest backend/tests -q
npm.cmd --prefix frontend run test
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
node scripts/verify-auth-browser.mjs
```

The direct pytest command skips the restore proof unless its exported/imported fixture is supplied. The full runner creates that fixture in a separate emulator and performs actual export/import:

```powershell
$env:REFUNDRADAR_TEST_TESSERACT = 'C:/Program Files/Tesseract-OCR/tesseract.exe'
node scripts/verify-phase10.mjs
```

It retains its historical filename but discovers current suites. It stops only its own isolated services. Auth tests create uniquely named users; the browser verifier retains its own synthetic test workspace. No verifier resets the normal demo. Emulator user accounts are ephemeral; restarting Auth without export does not restore those identities merely because Firestore records remain.

## Remaining deployment gates and exact next steps

1. Obtain separate approval for any public staging, project creation, IAM changes, credentials, Git publication and especially billing. Phase 12 authorizes none of these. Keep the existing unbilled Gemini project separate from any future billed compute project.
2. On an approved machine with Linux/container tooling, build the complete image and verify pinned model/data manifests, English OCR, subprocess cleanup, native imports, request timeouts, peak concurrent memory and cold/warm latency. Scan the actual image and resolve/re-review dependency findings. No feature may be dropped to pass sizing.
3. Decide whether compute and Firebase use separate projects. Cloud Run requires a billing account; placing it in the Firebase project upgrades that project to Blaze. A separately billed compute project can use explicitly granted cross-project access to a Spark Firebase project, whose quotas still apply. No project linkage was made here.
4. After approval, configure Firebase email/password Auth, authorized frontend domains, password policy and appropriate email-enumeration/abuse protection. Supply public web configuration and the matching backend project. No SMS sign-in is implemented. Assign any admin claim through an approved server/admin procedure; never allow self-registration to assign it.
5. Provision least-privilege server identity, cloud Firestore and deny-all client rules only after approval. Test real ADC and Auth revocation permissions. Seed only a new explicitly authorized synthetic workspace; do not migrate native records by default. Review retention, deletion and backups, including server-only route/quota documents.
6. Fill the Cloud Run template with the actual image, service account, API host and exact frontend origin; use staging without public traffic until host/auth configuration is correct. Fill Vercel public variables and validate deep links. Preserve backend-only secrets and Test-only provider settings.
7. Repeat two-user ownership tests against real staging, check token revocation/expiry, account/session recovery, shared quotas across instances, provider uncertain outcomes and genuine signed internet Test webhooks. Recheck CORS, headers, Checkout, accessibility and region-specific performance. Current in-process public admission limits are insufficient as a complete public abuse strategy.
8. Review quota forecasts, aggregate workspace read amplification, stored receipt/root document growth, backup/restore and rollback. Add approved operational monitoring and alerts. Public release is a separate approval after these results are reviewable.

## Expected costs and billing

All Phase 12 work used local emulators, open-source dependencies and existing hardware: **no paid service was activated**. Vercel Hobby and Firebase Spark can be billing-free within their product limits. Email/password Auth is a no-cost option subject to quotas; optional Identity Platform has additional daily limits and was not enabled. Spark password-reset email quota is currently 150/day. [Firebase plans](https://firebase.google.com/docs/projects/billing/firebase-pricing-plans), [Auth limits](https://firebase.google.com/docs/auth/limits).

Cloud Run's request-based free grant still requires billing. The Phase 11 illustrative 1-vCPU/2-GiB assumptions yield compute/request costs of approximately **$0 / $0.10 / $28.78 per month** at 10k / 100k / 1m calls, excluding cold starts, builds, images, transfer, logs and database charges. They are scenario math, not Phase 12 measured bills; authentication checks and quota transactions add overhead. Region and real CPU time matter. Spark can stop serving when its read/write quotas are reached; scaling compute does not solve that. [Cloud Run pricing](https://cloud.google.com/run/pricing), [detailed scenarios](DEPLOYMENT-FEASIBILITY.md).

Gemini remains free-project-only with no paid fallback; Razorpay remains Test-only with no real funds. Maximum instances and quota counters reduce exposure but are not a guarantee of a zero bill. Budgets are alerts, not hard spending caps. **Under the present no-billing constraint, keep the full application local.**

## File inventory

The following lists authored source/configuration/documentation changes. Generated dependency directories, caches and build output are excluded. Local evidence remains ignored under `.tools/phase12/`; the existing full-runner evidence under `.tools/phase10/` and earlier verifier directories was refreshed. No private `.env` was edited. `AGENTS.md` remains unchanged; the user's explicit Phase 12 request supplies current authorization.

### Created

- Backend: `backend/app/core/auth.py`, `backend/app/db/scoped.py`, `backend/tests/test_auth.py`, `backend/scripts/serve.py`, `backend/scripts/serve_auth.py`, `backend/requirements-runtime.in`, `backend/requirements-runtime.txt`.
- Frontend: `frontend/src/lib/auth.ts`, `frontend/src/components/Authentication.tsx`, `frontend/src/hooks/sessionContext.ts`, `frontend/src/hooks/useSession.ts`, `frontend/src/auth.test.tsx`, `frontend/src/auth-config.test.ts`, `frontend/vercel.json`.
- Tooling/deployment: `firebase.auth.json`, `scripts/auth-emulator.mjs`, `scripts/dev-auth.mjs`, `scripts/verify-auth-browser.mjs`, `deploy/cloud-run.service.example.yaml`.
- Documentation: `docs/HOSTING-READINESS.md`.

### Modified

- Backend composition/configuration/storage: `backend/app/main.py`, `backend/app/core/config.py`, `backend/app/db/firestore.py`, `backend/app/models/system.py`, `backend/app/api/v1/system.py`.
- Scoped integration: `backend/app/services/payments/sandbox.py`, `backend/app/api/v1/sandbox.py`, `backend/app/api/v1/assistant.py`.
- Backend tests/dependencies/packaging: `backend/tests/test_system.py`, `backend/requirements.in`, `backend/requirements.txt`, `backend/.env.example`, `backend/Dockerfile`.
- Frontend integration: `frontend/src/App.tsx`, `frontend/src/lib/api.ts`, `frontend/src/pages/Settings.tsx`, `frontend/src/services/storage.ts`, `frontend/src/index.css`, `frontend/vite.config.ts`.
- Frontend/tool dependencies and examples: `frontend/package.json`, `frontend/package-lock.json`, `frontend/.env.example`, root `package.json`; root lockfile was synchronized through npm's lock-only command.
- Emulator configuration: `firebase.json` adds Auth configuration; the normal start/export scripts still explicitly select Firestore.
- Documentation: `README.md`, `PROJECT.md`, `ARCHITECTURE.md`, `ROADMAP.md`, `docs/DESIGN.md`, `docs/screenshots/settings.png`. The native smoke refreshed all eight screenshots; the other seven have unchanged content hashes.

Important ignored evidence: `baseline.json`, `preservation.json`, `packaging.json`, `memory-auth.json`, `process-tree-auth.json`, audit JSON files and the 31 auth browser screenshots/`result.json` under `.tools/phase12/`. They contain synthetic evidence, not deployment credentials.

**Phase 12 implementation and available local verification are complete. Linux/container and cloud verification remain explicit deployment gates. Stop here; no deployment phase has begun.**
