# Phase 8 — Razorpay Sandbox

**Phase 8 is complete.** The user's private Test credentials authenticated successfully. Genuine Standard Web Checkout success/failure, server signature verification, captured payments and processed partial/full refunds were verified through the real Razorpay Test API, FastAPI and local Firestore. No provider responses or checkout callbacks were mocked in the genuine runs. Stop after Phase 8; do not begin Phase 9.

## Boundaries

This is a local synthetic portfolio integration, not payment infrastructure. Only `rzp_test_` credentials are accepted; live prefixes fail configuration validation even when disabled. No bank linking, KYC submission, billing, paid services, public deployment or tunnel is required or authorized. Use official dummy test details, never actual card numbers or UPI accounts. Ordinary merchant refunds do not establish qualifying failed-payment reversals or RBI compensation.

The Payment Sandbox page is separate from the internal simulator. Orders have `source=razorpay_sandbox`, `test_mode=true`, provider IDs and explicit evidence labels. Internal transactions have `source=internal_simulation`. Existing dashboard totals, simulator balances, OCR drafts and regulatory assessments continue to use the internal ledger. Provider amounts are deliberately not mixed into those totals. The internal reset retains sandbox records and all operation receipts.

## Local configuration and account setup

Use your own Razorpay account at https://dashboard.razorpay.com/. Sign up/sign in personally and handle email/mobile verification yourself. Select **Test Mode**, then Account & Settings → API Keys → Generate Test Key (wording may change). The key ID must begin `rzp_test_`. Do not activate Live Mode, enter bank details, purchase anything or invent business/identity information. If Test Mode is gated behind activation/KYC, stop and use official support; local mocks remain available.

Privately add to `backend/.env` (never chat, frontend or Git):

```dotenv
REFUNDRADAR_RAZORPAY_ENABLED=true
REFUNDRADAR_RAZORPAY_TEST_KEY_ID=<your rzp_test_ key ID>
REFUNDRADAR_RAZORPAY_TEST_KEY_SECRET=<your test key secret>
REFUNDRADAR_RAZORPAY_WEBHOOK_SECRET=<independent random local secret, at least 24 characters>
```

Keep the integration disabled until all four settings exist. Generate the webhook secret locally with Python's `secrets` module; it is independent of the API secret and does not require registering a public webhook URL. Restart the one-worker backend after editing. `.env` is excluded by `.gitignore`. The API secret and webhook secret are never returned. Only the public Test Key ID is sent to hosted Checkout; no `VITE_` secret exists.

This workspace is now configured and enabled with the user's private Test keys and a separately generated local webhook secret. No account registration, live activation, billing change or bank linking was performed during completion. Configuration validation hides input values in startup errors.

## Architecture and failure handling

`app/models/sandbox.py` defines typed requests/responses and integer paise (maximum ₹10,000 per order). `app/api/v1/sandbox.py` exposes `/api/v1/sandbox/status`, `/orders`, order detail, `/checkout`, `/verify`, `/sync`, `/refunds` and `/webhooks/{razorpay,replay}`. `services/payments/razorpay.py` uses documented HTTPS REST through the existing requests dependency. No payment SDK or new UI library is required. Checkout's official script loads only when requested.

Before an outbound POST, one atomic repository transaction stores an operation UUID, canonical request, stable receipt and any refund reservation. The external call happens outside the replayable database callback. Repeated UUIDs return the durable result; a different body with the same UUID returns conflict. Order receipts and refund idempotency headers retain stable identities. Concurrent requests cannot spend the same reserved refund balance twice.

Timeouts, malformed success responses, HTTP 409 and server errors are uncertain. They retain reservations and block new mutations. The app **never automatically repeats an uncertain POST**. Synchronization uses GETs: order receipt lookup, stored order/payment binding, payments and refunds. API-confirmed pending refunds stay reserved; processed refunds reduce available balance; definite failures release their reservation. Razorpay's payment-level `amount_refunded` can include pending refunds: the balance helper counts known pending amounts once, reports only processed rows as refunded, and reserves any unexplained aggregate amount conservatively. The aggregate may decrease after a pending refund fails; completed refund rows remain monotonic. If reads cannot locate an uncertain refund, its reservation remains held for manual investigation. A crash between intent and dispatch can therefore require manual review; this prototype has no background reconciliation worker.

Checkout's browser callback is untrusted. The backend checks the returned order against the server-stored order, verifies HMAC-SHA256 with constant-time comparison, fetches provider state and validates amount/currency/order/payment relationships. Authorized is distinct from captured; only captured payments can be refunded. After any payment attempt use a fresh order. No explicit capture API is implemented: if account auto-capture has not completed, synchronize later rather than claiming success.

Native `<dialog>` occupies the browser top layer, above a provider's z-index overlay. The details dialog therefore suspends while hosted Checkout is open and restores on dismissal/success/failure. The provider widget closes before restoring details; automatic checkout retries are disabled so a failed attempt uses a fresh order. This was a real-browser-discovered issue, now covered by an interaction regression check and genuine hosted checkout verification.

Firestore adds `sandbox_orders`, `sandbox_operations`, `sandbox_webhooks` under the existing local workspace guard. Missing new indexes mean empty collections for older workspaces; no destructive migration occurs. Events, operations, refund reservations and webhook receipts share the atomic unit of work. API reads are bounded below 100 entities per provider collection; larger/incomplete histories fail closed instead of silently truncating reconciliation. Each order retains the latest 150 display events; durable idempotency receipts remain.

## Webhooks and local replay

Raw request bytes are bounded at 256 KiB and verified before JSON parsing. Event IDs plus payload digests are persisted atomically with reconciled status. Identical duplicates return the existing result without another provider call. Reused IDs with different bytes are rejected. Older notifications cannot regress captured/processed state. An event is a prompt to fetch current provider state, not proof of payment/refund completion.

`/webhooks/replay` always records `local_signed_replay`. `/webhooks/razorpay` records `signed_webhook_endpoint`, which authenticates a secret but does not prove genuine internet delivery. No public tunnel has been set up. To replay against an already server-known test payment:

```powershell
backend/.venv/Scripts/python.exe backend/scripts/replay_sandbox_webhook.py LOCAL_ORDER_ID PAYMENT_ID --event-id local-example-1
# Repeat the exact command to check duplicate acceptance.
```

## Verification evidence

Final complete run: **284 backend tests passed in 49.78s**, including explicit Firestore and restored-export proof (no skips); **54 frontend tests passed in 12.70s**, TypeScript/lint/production build passed. All eight normal app routes mounted without page exceptions. Real processed-refund details rendered at desktop and mobile widths. Isolated mock-browser workspaces were removed; the normal demo workspace and its 15 internal transactions were preserved.

The final exact-value scan checked 179 source/documentation/log/build/evidence files and found no configured Gemini API key, Razorpay API secret or webhook secret outside the private backend environment. Ignore rules and the `rzp_test_` prefix were checked. Only the public test Key ID is allowed in checkout configuration. No private credential values were displayed.

### Main implementation files

| Area | Files |
| --- | --- |
| Backend configuration/HTTP | `app/core/config.py`, `app/main.py`, `app/api/v1/sandbox.py`, `app/api/v1/system.py`, `.env.example` |
| Schemas and payment logic | `app/models/sandbox.py`, `app/models/ledger.py`, `app/services/payments/razorpay.py`, `app/services/payments/sandbox.py` |
| Durable storage | `app/db/repository.py`, `app/db/firestore.py` |
| Frontend workflow | `src/pages/Sandbox.tsx`, `src/models/sandbox.ts`, `src/lib/api.ts`, `src/lib/razorpayCheckout.ts`, `src/components/UI.tsx`, `src/App.tsx`, `src/index.css` |
| Source/reset clarity | `src/models/transaction.ts`, `src/components/TransactionDetails.tsx`, `src/components/TransactionTable.tsx`, `src/pages/Settings.tsx` |
| Tests and verification | `backend/tests/test_sandbox.py`, `fake_razorpay.py`, `sandbox_browser_fixture.py`, frontend `sandbox.test.tsx`, updated compatibility tests, `scripts/verify-sandbox-{browser,live}.mjs`, backend `scripts/{replay_sandbox_webhook,verify_sandbox_records}.py` |
| Project metadata/docs | backend requirements input/lock, root npm scripts, README, PROJECT, ARCHITECTURE, ROADMAP, AGENTS, DESIGN, COMMANDS and this report |

Backend paths in the first three rows are relative to `backend/`; frontend paths are relative to `frontend/`. Existing requests 2.34.2 is now an explicit direct dependency; no additional package or system installation was needed for genuine completion.

An earlier concurrent run reported 283 passed/one Firestore RPC deadline failure. The bounded emulator adapter returned its explicit busy/unavailable error; after separating live browser work from the full suite, the complete rerun passed. This local prototype's 2-second RPC deadlines can still produce retryable 503 responses under load; no storage fallback or payment retry was introduced.

### Genuine Test Mode completion

All amounts below are synthetic Test Mode rupees; no real money moved.

| Workflow | Observed result |
| --- | --- |
| Standard Checkout success using Razorpay's official mock bank | Genuine callback verified server-side; provider API confirmed capture |
| Partial then remaining refund on ₹10 payment | ₹3 and ₹7 accepted by the Test API; both later confirmed `processed`; refundable balance ₹0 |
| Separate one-request full refund | ₹10 refund on another captured ₹10 payment; confirmed `processed`; refundable balance ₹0 |
| Standard Checkout failure using official mock bank Failure button | Provider API confirmed failed payment, no capture and no refund action |
| Order/refund repeat with original operation UUID | Existing order/refund returned; no additional refund record |
| Tampered checkout and raw-body signatures | Rejected with HTTP 400 |
| Signed local older notification and exact duplicate | Accepted once, no captured-state regression; persisted `local_signed_replay` receipt |
| Fresh Firestore adapter and backend restart | Five sandbox orders, verified payments/refunds and receipts retained; internal snapshot unchanged |

Five genuine test orders remain: three captured payments (two fully refunded, one additional synthetic test capture retained), one failed payment and one abandoned/created attempt. Three provider refund IDs are confirmed processed, totalling ₹20. Two definite provider-rejected remaining-refund attempts are retained as failed local intents; they produced no provider refund ID and did not consume the refundable balance. Razorpay returned only `BAD_REQUEST_ERROR: invalid request sent`; the exact provider cause was not established. After reconciliation, an additional genuine test capture and a later explicit new attempt, the remaining refund succeeded. No real top-up, purchased credit, account change or automatic uncertain POST retry was used.

Reproducible verification tools (explicit genuine calls, never ordinary unit tests):

```powershell
npm.cmd run verify:sandbox-live
# Optional explicit paths used during completion:
node scripts/verify-sandbox-live.mjs --test-balance-only
node scripts/verify-sandbox-live.mjs --resume-success=LOCAL_ORDER_ID
node scripts/verify-sandbox-live.mjs --full-only
backend/.venv/Scripts/python.exe backend/scripts/verify_sandbox_records.py
```

Each browser invocation creates Test Mode orders/payments unless explicitly resuming an existing captured order. Do not rerun an uncertain mutation: use synchronization first. The genuine script uses official hosted checkout and mock bank buttons without intercepting requests or replacing `window.Razorpay`. Evidence is in ignored `.tools/phase8-live/report.json`, `test-balance-report.json`, `full-refund-report.json`, `records-proof.json`, `routes-report.json` and rendered PNGs. No HAR, credential-bearing network dump or private key is stored there. `records-proof.json` includes the backend restart comparison. A verified CLI emulator backup was exported to `.emulator-backups/2026-12-27T11-55-15-644Z` without stopping the running services.

- Backend endpoint/service tests cover both isolated memory and real Firestore Emulator repositories: signatures, identity binding, strict paise, successful/failed/authorized payments, partial/full/pending refunds, excessive/concurrent/duplicate requests, uncertain accepted outcomes, rejected outcomes, out-of-order payment/refund notifications, duplicate/conflicting event IDs, body limits and repository restart persistence.
- `frontend/src/sandbox.test.tsx`: seven interaction checks, including native-dialog handoff/dismissal; jsdom is not visual verification.
- `scripts/verify-sandbox-browser.mjs`: actual headless Chrome, actual React/FastAPI and an isolated Firestore workspace, **mocked provider and mocked hosted Checkout**. Captured callback/signature verification, partial/full/excessive refunds, failed attempt, raw-body signed local replay, duplicate handling and responsive 375/768/1024/1440px screenshots passed with no page exceptions or document overflow. Screenshots were inspected. The normal app's unconfigured state was also observed. Evidence is in ignored `.tools/phase8-browser/report.json` and PNGs.
- The browser fixture lives only in `backend/tests/sandbox_browser_fixture.py`, binds loopback 8001 and cleans its uniquely prefixed test workspace on graceful shutdown. It is never imported by the real application and cannot be selected through production settings. Run it separately, then `node scripts/verify-sandbox-browser.mjs` from root.
- **Remaining limitation:** genuine internet webhook delivery was not configured or verified. Signature/duplicate/older-event checks use explicitly labelled local replay against genuine provider records and current Test API reads. No public tunnel is required or enabled. Screen-reader/physical-device certification and production settlement behavior remain outside this local prototype.

The genuine flow above has now been executed, rather than inferred from mocked tests or a successful build. Normal records are labelled `razorpay_test_api`; local replay events retain their separate origin. Future provider errors must remain explicit and must not fall back to mock success.

## Official references

- [Sandbox setup and separate Test keys](https://razorpay.com/docs/api/sandbox-setup/)
- [Account setup and Test Mode](https://razorpay.com/docs/payments/set-up/)
- [Standard Checkout integration and signature verification](https://razorpay.com/docs/payments/payment-gateway/web-integration/standard/integration-steps/)
- [Webhook documentation](https://razorpay.com/docs/webhooks/)
- [Idempotency, retries and refund receipts](https://razorpay.com/blog/payment-gateway-webhooks-india/)
