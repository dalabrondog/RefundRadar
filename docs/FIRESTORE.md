# Phase 5: local Firestore persistence

Implemented 27 December 2026. Synthetic local portfolio prototype only. No live Firebase project, billing, production credentials, frontend database SDK or cloud deployment. Stop after Phase 5.

## Environment and dependencies

Inspected Python **3.14.3** (existing uv virtual environment), Node **24.14.1**, npm **11.11.0**, Java/Javac **25.0.1**. Firebase CLI was missing and was installed locally as **firebase-tools 16.0.1** in the root tooling package, separate from frontend dependencies. The CLI downloaded Firestore Emulator **1.23.0** and Emulator UI **1.15.1** into its user cache. No missing system prerequisite remains.

Added Python **google-cloud-firestore 2.34.3** and its required dependencies, including grpcio **1.86.1**, google-api-core **2.46.2**, google-auth **2.63.7**, protobuf **7.37.1**, google-cloud-core **2.9.2** and proto-plus **1.29.0**. The full resolved Python versions are in backend/requirements.txt; root package-lock.json pins Firebase tooling. Frontend dependencies are unchanged.

Official references consulted:

- [Connect to the Firestore Emulator](https://firebase.google.com/docs/emulator-suite/connect_firestore): demo projects, explicit emulator host and emulator limitations.
- [Install/configure Emulator Suite](https://firebase.google.com/docs/emulator-suite/install_and_configure): current Node 22+/JDK 25+ prerequisites, local ports and import/export.
- [Firestore transactions](https://firebase.google.com/docs/firestore/manage-data/transactions): reads precede writes; callbacks can retry; operations commit atomically.

## Architecture

React → existing shared HTTP client → FastAPI → LedgerService → configured repository → local Firestore. React never connects directly to Firestore. Regulatory rules remain in the versioned JSON catalog; no migration into the database was justified.

The original context manager cannot replay its caller's body when Firestore retries. The repository abstraction now adds `run(callback)` for mutations. LedgerService places the complete existing mutation inside that callback: operation-ID check, balance reservation, transition validation, revision, entity changes, event and receipt. The Firestore SDK retries the whole callback on contention, so validation always uses the current committed state. No external side effects occur in callbacks.

The in-memory adapter implements the same callback under its existing rollback/RLock boundary and remains available for isolated tests. Existing read methods retain unit_of_work; the Firestore implementation returns a detached consistent snapshot and rejects mutations through that read context. Use run(callback) for writes.

For this small workspace, all reads occur in one Firestore transaction after reading a workspace guard document. Every mutation updates that guard. Related collection reads, duplicate-reference checks, dashboard calculations and balances therefore use one coherent revision. Only changed entity documents/new receipts and the metadata are written. All reads precede all writes. No split batches or process-local lock masquerades as distributed financial atomicity.

This aggregate design deliberately trades throughput for clarity and consistency. It reads all workspace documents and receipts per operation. Updates involving more than 450 entity writes fail atomically with a capacity error; large workspaces/receipts and Firestore document/request limits still require maintenance. This is not production payment infrastructure. Continue using one Uvicorn worker for the portfolio workflow; cross-adapter concurrency is tested, but high-scale deployment is outside scope.

## NoSQL schema

Default database: `(default)`. Project: `demo-refundradar`. Root: `workspaces/demo`.

| Document path | Stored content |
| --- | --- |
| `workspaces/{workspace}` | schema_version=1, tick, revision, synthetic_only, stable ordered entity-ID indexes |
| `.../transactions/{transaction_id}` | Existing ID/reference, merchant, integer amount/debit paise, method, scenario, independent payment status, dates, failure facts |
| `.../refunds/{refund_id}` | Transaction relationship, amount paise, independent refund status, expected/completion dates, reference |
| `.../disputes/{dispute_id}` | Transaction relationship, reason, reference, independent dispute status, timestamps |
| `.../events/{event_id}` | Transaction/entity relationships, event title, prior/new state and timestamp |
| `.../operations/{operation_id}` | Canonical request signature, response-model type and full original response receipt |

Amounts remain Firestore integers in paise; no floating-point currency conversion. Dates/aware timestamps are stored as the same ISO strings used by the validated API contracts and reconstructed by Pydantic. Status enums persist as strings. Document IDs preserve UUIDs and original seed IDs. Stable ordering indexes avoid changing existing list/dashboard order merely because Firestore returns documents in ID order.

Dashboard values are derived from the transactional snapshot rather than separately stored counters that could drift. Filtering/sorting/pagination remain server-side over that snapshot, preserving existing contracts without unnecessary indexes. This is bounded demo querying, not scalable indexed search.

Complaint generation remains deterministic and read-only. Existing draft edits are explicitly dialog-local; persisting them would change the product contract. They are not stored or automatically sent. Draft inputs, transactions and events are durable through the emulator export/import workflow.

## Atomicity, idempotency and initialization

- Active refunds reserve money; completed refunds count as recovered; failed refunds release reservations. Payment/refund/dispute states remain separate.
- All relevant changes and the operation receipt commit together. Repeated identical operation IDs return the original typed response; conflicting payloads return 409, including across backend restarts.
- Reset replaces entities/events in the configured local workspace, preserves operation receipts and requires the existing frontend confirmation. Old receipts can refer to pre-reset records; clients refresh current state after replay. API endpoints remain local, unauthenticated development endpoints; UI confirmation is not an authorization mechanism.
- Initialization is lazy on first workspace read/check/write. An absent root with no children atomically receives the unchanged 12-record synthetic dataset. Existing records are never reseeded during normal startup.
- Missing root with orphan children, unsupported schema or inconsistent ordered indexes yields a service error instead of silently overwriting data. The first development schema's missing order index is upgraded from stored entities without replacing them.
- Regulatory calculations read one copied aggregate and retain existing effective-date, calendar-day, integer-paise and partial-review behaviour.

## Local configuration and service status

backend/.env.example:

```dotenv
REFUNDRADAR_STORAGE_MODE=firestore
REFUNDRADAR_FIRESTORE_EMULATOR_HOST=127.0.0.1:8080
REFUNDRADAR_FIRESTORE_PROJECT=demo-refundradar
REFUNDRADAR_FIRESTORE_WORKSPACE=demo
```

An explicit host is required. Only `127.0.0.1:port` or `localhost:port` is accepted; localhost normalizes to the literal loopback address. URL schemes, wildcard/external hosts, missing endpoints and non-demo projects are rejected. The adapter uses anonymous emulator credentials and ignores ambient Google account/project selection. It sets the SDK's standard emulator variable only during locked client construction and restores the previous environment immediately; clients retain their own local endpoint. No credentials are discovered or hardcoded.

Per-client transaction control RPCs use bounded timeouts/no broad network retries. The pinned SDK's high-level helper does not expose these control-RPC timeouts, so the adapter wraps its begin/commit/rollback methods on that client only. Integration tests cover this compatibility boundary. API database failures return 503 with `database_unavailable`; no memory fallback exists. A timed-out commit has uncertain outcome, so retry the same operation ID/form to reconcile through the receipt.

`GET /api/v1/health` remains process liveness, preserving its contract. New `GET /api/v1/storage` returns mode, available, project, endpoint, workspace, persistence and message; HTTP 200 describes status even when available=false. Actual database operations return 503 when unavailable. Settings stays reachable during a workspace error, shows separate database status, allows a status recheck, and disables reset/export when unavailable. Reconnect backend/Try again refreshes workspace data after recovery.

## Windows setup and startup

From repository root, only if dependencies need installation:

```powershell
npm.cmd ci
uv pip sync --python backend/.venv/Scripts/python.exe backend/requirements.txt
# Copy only when your .env does not exist; preserve existing values.
Copy-Item backend/.env.example backend/.env
Set-Location frontend
npm.cmd ci
```

Three VS Code PowerShell terminals:

```powershell
Set-Location 'C:\Users\dalab\OneDrive\Documents\refund radar'
npm.cmd run emulators
```

```powershell
Set-Location 'C:\Users\dalab\OneDrive\Documents\refund radar\backend'
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```powershell
Set-Location 'C:\Users\dalab\OneDrive\Documents\refund radar\frontend'
npm.cmd run dev
```

No activation, execution-policy change, Firebase login or live project creation is needed. Optional backend --reload is for code development only; database records now survive a Python reload. Do not launch duplicate services while ports are occupied.

| Service | Local address |
| --- | --- |
| Frontend | http://localhost:5173 |
| FastAPI / Swagger | http://localhost:8000/docs |
| Emulator UI | http://127.0.0.1:4000/firestore |
| Firestore endpoint | 127.0.0.1:8080 |
| Emulator hub / logging / websocket | 127.0.0.1:4400 / 4500 / 9150 |

firebase.json binds emulator services locally. Rules deny direct client reads/writes; the server emulator client and Emulator UI have administrative access. This is a local boundary, not production authentication. Do not expose these ports publicly or deploy these files as a production service.

## Backup, orderly shutdown and restore

The root Node helper uses project-local Firebase tooling and never modifies a live project. Normal start imports `.emulator-data` when a valid manifest exists, and exports there on orderly exit. An existing saved directory without a manifest is rejected rather than silently starting an empty database.

Explicit full database backup while the emulator is running:

```powershell
Set-Location 'C:\Users\dalab\OneDrive\Documents\refund radar'
npm.cmd run emulators:export
```

This creates a new timestamped `.emulator-backups/<timestamp>` directory and checks the export metadata. It includes all emulator workspaces, entities, events and receipts. CSV export is only a transaction report and is not a database backup. Quiesce mutations for a known business-level snapshot. Keep a copy outside this machine if long-term durability matters.

For orderly shutdown, press Ctrl+C once in the emulator terminal and wait for Export complete and shutdown messages. On Windows, wait until those messages finish before answering any Terminate batch job prompt. A second Ctrl+C/force kill can lose unexported changes. Backend/browser restarts alone do not clear Firestore; emulator memory does not survive an unexpected stop without a completed export.

To restore an explicit backup, stop the emulator first, then:

```powershell
npm.cmd run emulators:restore -- .emulator-backups/<timestamp>
```

Replace the placeholder with the printed backup folder. Do not type the angle brackets literally. This imports that snapshot into a newly started emulator, and subsequent orderly exit exports to `.emulator-data`; it does not overwrite the source backup. Restoring an older backup discards newer unexported session changes, so export first when needed. Normal `npm.cmd run emulators` imports the last orderly `.emulator-data` export.

The raw Firebase CLI binary initially hit a Windows libuv shutdown assertion after reporting a successful explicit export. The backup helper now uses Firebase's supported programmatic Promise API and lets handles drain naturally. It was executed successfully with exit 0. The initial export was independently restored and checked, not trusted merely from its success message. An upstream report of the same class of problem is [firebase-tools issue 11099](https://github.com/firebase/firebase-tools/issues/11099). No installed dependency source was patched.

Generated data, backups, logs, dependencies and .env files are ignored. Firebase downloads live in its user cache. Preserve synthetic data only.

## Tests and actual verification

Unit tests remain isolated from Firestore through explicit memory configuration and a pytest-only environment default. Normal pytest can run without emulator/data/credentials; emulator cases explicitly skip unless opted in.

```powershell
Set-Location 'C:\Users\dalab\OneDrive\Documents\refund radar\backend'
.\.venv\Scripts\python.exe -m pytest -q
# With emulator already running, opt into integration tests:
$env:REFUNDRADAR_TEST_EMULATOR='127.0.0.1:8080'
.\.venv\Scripts\python.exe -m pytest -q
```

Contract tests use random `test-*` workspaces and delete only their own workspace. Memory/Firestore share rollback, seed, create/retrieve, lifecycle, balance/concurrency, duplicate-reference, identical/conflicting receipt, pagination/filter/sort, dashboard and reset assertions. Regulatory integration verifies the original deadline/rate and frozen amount after full reversal. Production/missing-host rejection and a closed-loopback-port API test verify 503 without fallback.

A separate read-only restore test requires `REFUNDRADAR_RESTORED_PROOF`, pointing to an ignored proof file created in an isolated `test-export-*` workspace before a real CLI export/stop/import cycle. It compares the full restored snapshot. This opt-in test does not fabricate an export or read the normal demo workspace. The session's proof remains in `.emulator-backups/export-proof.json`; regenerate it with a new isolated workspace if starting from a different emulator export.

Executed final integration run with both explicit environment variables: **185 backend tests passed in 20.78 seconds**. This includes all previous 164 backend tests. Frontend: **36 passed in 8.12 seconds**, including previous 34 plus storage offline/recovery and Settings-availability checks. TypeScript, lint and production build passed; Vite built 2263 modules, JS 324.03 kB / 100.83 kB gzip. Static Python checks passed.

Actual native Chrome + service verification:

1. Created `FIRESTORE-CHROME-1227`, synthetic UPI P2P failed debit INR 1000 dated 18 December, beneficiary not credited, domestic yes/customer fault no.
2. Saw the document in Emulator UI under `workspaces/demo/transactions/3c007dc5-744c-4067-8dba-2678dee90756`, including integer 100000 paise, failure facts and the reference.
3. Created refund `55aa56a8-10f7-40b1-ac22-d4901bb8af73` and moved it pending → processing → completed in Chrome. Payment stayed failed.
4. Detail assessment showed 19 December deadline, INR 100 estimated/final modelled compensation and accrual stopped 20 December.
5. Restarted the real FastAPI process. Compared the complete transaction/refund/event JSON snapshot before/after: unchanged.
6. Explicitly exported, stopped and imported the emulator. The same complete browser-created snapshot remained unchanged.
7. Stopped the database while FastAPI stayed online. API returned 503; Chrome showed database Unavailable and a service error, disabled creation after refresh, and kept Settings reachable. No substitute dataset was shown.
8. Created a separate isolated export proof, sent one Ctrl+C to the interactive emulator terminal, observed automatic export completion/clean shutdown, restarted using normal import and passed the full-snapshot restore test.

Final Chrome recovery check showed Connected and 13 backend records after Try again. Restored Refund Tracker and Disputes pages rendered with the existing design. Desktop Settings, creation/details, regulatory output and Emulator UI were inspected during this phase; the prior full responsive audit remains in FRONTEND-AUDIT.md. No new exhaustive physical-device review is claimed. Browser automation briefly reset during form entry; the form was inspected again before submission. No unconfirmed action was assumed complete.

## Files and limitations

New: root package.json/package-lock.json, firebase.json, .firebaserc, firestore.rules, firestore.indexes.json, scripts/emulators.mjs, backend/app/db/firestore.py, backend/tests/conftest.py, test_repository_contract.py, test_emulator_restore.py, frontend/src/services/storage.ts and this document. Created ignored local backend/.env and generated emulator exports/backups.

Modified: backend repository protocol/in-memory adapter, LedgerService callback boundary, configuration, main wiring/version, system router/models, ledger reset documentation, requirements.in/requirements.txt and existing tests' explicit memory/version expectations. Frontend Settings, shell error routing, creation/error-boundary copy and interaction tests. Root README/PROJECT/ARCHITECTURE/ROADMAP/AGENTS, docs/COMMANDS/DESIGN, frontend README and .gitignore updated.

Limits: emulator is not production Firestore and does not prove production contention, indexes, quotas, security or durability. Aggregate reads and growing receipts suit small synthetic workspaces only. SDK internals used for timeout control are pinned/tested. Unexpected shutdown can lose changes since the last complete export. There is no encryption/authentication feature, multi-user tenancy or real financial integration. Full accessibility certification/physical-device review remain outside this persistence phase.

Root npm audit reports **seven moderate findings** in Firebase tooling's transitive glob/minimatch/archiver/exegesis chain. Non-forced npm audit fix did not resolve them; its proposed forced change downgrades Firebase CLI across major versions and was not applied. They are development-tool findings, not frontend bundle dependencies; reassess when upstream releases a compatible fix. No high/critical findings were reported in that root audit.

No Phase 6, Gemini, RAG, OCR, payment provider, billing, deployment, commit or push.
