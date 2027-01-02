# RefundRadar

A full-stack portfolio application for understanding Indian digital payment failures, tracking refunds and exploring source-backed financial guidance.

**Local prototype. Synthetic transactions. Razorpay Test Mode only. No bank account or real money is connected.** Source: [dalabrondog/RefundRadar](https://github.com/dalabrondog/RefundRadar). The application runs locally; there is no hosted application deployment.

Cloud deployment is paused at the Phase 14 image-security gate. The verified Phase 13B branch has been merged into `main`; no live URL is published until security remediation and hosted verification succeed. See [deployment status and next steps](docs/LIVE-DEPLOYMENT.md).

![RefundRadar operations overview](docs/screenshots/overview.png)

## The problem

A failed payment, an account debit, a pending reversal and a merchant refund describe different events. Treating them as one status makes it difficult to explain what happened or what a user should check next. RefundRadar models these states separately and combines an operations workspace with reviewed regulatory rules, screenshot extraction and optional AI explanations.

The project demonstrates backend accounting invariants, persistent idempotency, transactional document storage, authentication, retrieval, third-party payment verification and automated testing. It provides educational estimates and editable complaint drafts; it does not determine bank liability or submit complaints.

## Features

- **Payment workspace:** search, filters, pagination, CSV export, event history and independent payment/refund/dispute workflows. All simulator money uses integer paise.
- **Regulatory assessments:** versioned RBI rules, effective dates, India-time deadlines, evidence checks and separately labelled compensation estimates.
- **Screenshot review:** local Tesseract/OpenCV OCR, candidate confidence/ambiguity, editable fields and explicit review before a transaction can be saved.
- **Source-backed assistant:** pinned CPU embeddings and FAISS retrieval, citations, transaction explanations and local complaint facts. Optional Gemini receives only consented public context.
- **Payment sandbox:** Razorpay Standard Test Checkout, server verification, durable order/refund intent, full/partial refunds, reconciliation and signed webhook deduplication.
- **Public analytics:** pinned PhonePe Pulse aggregates, exact Decimal INR, calendar-based growth, state/district comparisons, charts and provenance-aware downloads.
- **Private accounts:** Firebase email/password registration, login, recovery and logout; verified backend identity, user-owned workspaces and cross-user authorization checks.

| Data scope | Representation | Boundary |
| --- | --- | --- |
| Internal simulator | Synthetic records; integer paise | Own transaction/refund/dispute lifecycle |
| Razorpay sandbox | Test provider records; integer paise | Separate from simulator balances and RBI compensation |
| PhonePe analytics | Public aggregates; Decimal INR strings | Never used to infer individual failure/refund rates |

![Public payment analytics](docs/screenshots/analytics.png)

## Architecture

```mermaid
flowchart LR
  UI[React and TypeScript] -->|HTTP JSON / multipart / ID token| API[FastAPI]
  UI --> Auth[Firebase Auth / local Auth Emulator]
  API --> Identity[Token verification and UID scope]
  Identity --> Services[Ledger / refunds / disputes / sandbox]
  Services --> DB[(Firestore Emulator / prepared cloud adapter)]
  API --> Rules[Reviewed RBI catalog]
  API --> OCR[Bounded Tesseract / OpenCV worker]
  API --> RAG[Local CPU embeddings / FAISS]
  RAG -. consented public context .-> Gemini[Optional Gemini free project]
  Services -. Test HTTPS only .-> Razorpay[Razorpay Test API]
  UI -. Standard Test Checkout .-> Razorpay
  API --> Pulse[Validated offline PhonePe snapshot]
```

FastAPI owns business rules and persistence. The browser never accesses Firestore directly. Repository callbacks commit balances, events and operation receipts atomically; external provider calls run outside replayable callbacks. Public analytics has no workspace database dependency.

## Technology stack

Exact direct/transitive versions are pinned in the npm lockfiles and `backend/requirements.txt`; Linux CPU packaging uses `backend/requirements-runtime.txt`.

| Area | Technologies and role |
| --- | --- |
| Frontend | React 19, TypeScript 7, Vite 8, React Router 7, Tailwind CSS 4 and Lucide; components, routing, typed contracts and the shared visual system |
| API | Python 3.14.3, FastAPI, Pydantic/pydantic-settings, Uvicorn; validation, configuration, service composition and ASGI serving |
| Identity/storage | Firebase Web Auth 13.5.1, firebase-admin 7.8.0, Google Cloud Firestore SDK and Firebase Emulator Suite; identity verification and atomic document persistence |
| OCR | Tesseract English, pytesseract, OpenCV headless, Pillow, NumPy and python-multipart; bounded local image processing |
| Retrieval/AI | ONNX Runtime, quantized MiniLM, Tokenizers, Hugging Face Hub, FAISS CPU and google-genai; pinned local retrieval and optional Gemini wording. PyTorch/Sentence Transformers are optional evaluation tools. |
| Payments/rules/data | Razorpay REST via Requests and Standard Checkout; Python decimal/datetime/hmac; reviewed RBI JSON catalog and PhonePe Pulse offline ETL |
| Testing | Pytest, FastAPI TestClient/httpx2, Vitest, Testing Library, user-event, jsdom and Playwright |
| Tooling | Node 24.14.1, npm, Java 25, uv, Git, TypeScript and Oxlint; Firebase CLI is a local dev dependency |
| Delivery preparation | Docker/Compose, unprivileged Nginx, Vercel configuration, Cloud Run template and pinned GitHub Actions; hosted execution remains unverified |
| Dependency review | npm audit, pip-audit and an expiring reviewed-findings policy |

## Installation

Windows/VS Code is the primary verified environment. Work in a **fresh source copy** with Python 3.14.3, Node 24, Java 25, Git and uv available. Tesseract must be installed separately with English traineddata. Docker and cloud credentials are not required. Do not recreate a working environment or overwrite private configuration.

From the project root in PowerShell:

```powershell
uv venv --python 3.14.3 backend/.venv
uv pip sync --python backend/.venv/Scripts/python.exe backend/requirements.txt
npm.cmd ci
npm.cmd ci --prefix frontend
if (!(Test-Path backend/.env)) { Copy-Item backend/.env.example backend/.env }
if (!(Test-Path frontend/.env)) { Copy-Item frontend/.env.example frontend/.env }
```

Use `npm.cmd` when PowerShell blocks `npm.ps1`; environment activation and execution-policy changes are unnecessary. Set `REFUNDRADAR_TESSERACT_CMD` in the backend environment to your installed executable. The backend example already selects local Firestore, `demo-refundradar` and `127.0.0.1:8080`. Default external integrations are disabled.

Explicitly download the pinned public embedding model and build the index once:

```powershell
backend/.venv/Scripts/python.exe backend/scripts/build_rag.py --download-model
```

Model weights, virtual environments and caches are excluded from Git. Setup downloads require internet access; requests never download models or analytics datasets. Phase 13B uses the pinned quantized ONNX model and rebuilds a separately versioned index. Normal setup and the Linux container no longer install PyTorch or Sentence Transformers. Existing Windows virtual environments and reference weights can remain in place. See [Railway readiness](docs/RAILWAY-DEPLOYMENT.md) for measured resource limits and remaining blockers.

### Run the native demo

Open three terminals from the project root:

```powershell
# Terminal 1: keep running; wait for the emulator to be ready.
npm.cmd run emulators
```

```powershell
# Terminal 2
Set-Location backend
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

```powershell
# Terminal 3
Set-Location frontend
npm.cmd run dev
```

Open **http://localhost:5173**. API docs: **http://localhost:8000/docs**. Emulator UI: **http://127.0.0.1:4000/firestore**. Native mode deliberately preserves its single-user loopback demo.

Firestore records survive API restart. Stop the emulator with Ctrl+C once and **wait for export completion**; an unexpected shutdown can lose unexported changes. `npm.cmd run emulators:export` creates a verified backup. Use `npm.cmd run emulators:restore -- .emulator-backups/VERIFIED_FOLDER` only while the native emulator is stopped. Never delete data or reset a workspace to solve connectivity problems.

### Run authenticated local accounts

Keep Firestore running. In two more root terminals:

```powershell
npm.cmd run emulators:auth
```

```powershell
npm.cmd run dev:auth
```

Open **http://127.0.0.1:5174/register**. Use a fictional email and test password. Its API runs on 8012, and new accounts get separate empty `test-*` workspaces. The launcher disables external Gemini/Razorpay calls and leaves the native demo unchanged. Auth Emulator accounts are temporary unless separately exported; Firestore persistence alone does not restore account identity.

Optional Gemini/free-project and Razorpay/Test credentials belong only in ignored backend configuration. See the subsystem guides before enabling them. Firebase web configuration and the API URL are public frontend settings; Gemini, Razorpay secrets and service-account material must never be placed in `VITE_` variables.

## Authentication and security

Hosted mode requires Firebase ID tokens, explicit real project settings, HTTPS frontend origins and allowed API hosts. The backend verifies tokens/revocation, derives workspace ownership from verified UID and rejects cross-user entity access. Reset and local webhook replay require an admin claim in authenticated modes. Firestore server access uses IAM/ADC; deny-all browser rules do not replace backend authorization.

Request/body/processing limits, transactional shared generation quotas, sanitized errors, no-store private responses and a restricted OCR worker environment provide specific safeguards. Gemini cannot mutate records or send complaints. Razorpay accepts only `rzp_test_` credentials, verifies signatures/server state and retains uncertain reservations rather than automatically repeating POSTs.

See [hosting/security readiness](docs/HOSTING-READINESS.md) for boundaries and [publication readiness](docs/PUBLICATION-READINESS.md) for fresh scans. Private environment files, emulator exports, dependencies, models and build output are excluded from publication. No production-security certification is claimed.

## Testing

Recorded Phase 12 results: **336 backend tests and 71 frontend tests passed**, along with TypeScript, lint, production build and actual browser checks. Phase 13A clean-source reproduction and fresh audit results are reported separately in [PUBLICATION-READINESS.md](docs/PUBLICATION-READINESS.md).

Quick checks from the root:

```powershell
backend/.venv/Scripts/python.exe -m pytest backend/tests -q
npm.cmd --prefix frontend run test
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
```

Without explicit emulator/restore opt-in, backend integration tests are skipped. The comprehensive runner starts its own Firestore/Auth emulators on **8180/9199**, performs real export/stop/import, runs the suites and launches separate headless browser fixtures. It leaves normal services/data untouched:

```powershell
$env:REFUNDRADAR_TEST_TESSERACT = 'C:/Program Files/Tesseract-OCR/tesseract.exe'
npm.cmd run verify:phase10
backend/.venv/Scripts/python.exe scripts/security_scan.py
```

The historical runner name is retained; it now includes authentication isolation and authenticated browser journeys. It requires the built RAG index and Chrome (CI installs Chromium). Payment/Gemini provider tests are mocked; genuine historical provider evidence is labelled separately in the Phase 7/8 reports. Current remote verification status is available in [GitHub Actions](https://github.com/dalabrondog/RefundRadar/actions).

## Sources and reproducibility

- **PhonePe Pulse:** [official pinned release](https://github.com/PhonePe/pulse/tree/1239e9fa2c930c9a985c8bc9ab7d68da23e0b71c), revision `1239e9fa2c930c9a985c8bc9ab7d68da23e0b71c`, 2018 Q1-2026 Q3. The processed snapshot, manifest, per-source hashes and original [CDLA-Permissive-2.0 license](data/phonepe/LICENSE) are included. `.gitattributes` preserves their exact bytes. To rebuild explicitly from the pinned official source, run `backend/.venv/Scripts/python.exe backend/scripts/ingest_pulse.py --fetch`; the checked-in snapshot works without that source cache.
- **Embeddings:** [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41), Apache-2.0, revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`. Setup downloads the hash-verified `onnx/model_quint8_avx2.onnx`, tokenizer and configuration. Safetensors remain optional for reference evaluation. No model weight or untrusted pickle index is committed.
- **Regulations:** reviewed official RBI provisions and source locators are in the [source register](docs/regulatory/README.md). Corpus notes are scoped paraphrases, not a complete archive of RBI documents.
- **Examples/screenshots:** fictional transactions and generated payment screenshots; no personal financial documents are required.

Application source is licensed under the [MIT License](LICENSE), selected by the owner. Third-party data/model licenses remain separate: the root MIT license does not replace them.

## Known limitations and deployment status

- This is a portfolio prototype, not banking infrastructure. Its fixed simulator clock is 20 December 2026. Regulatory estimates require adequate evidence and are not guaranteed awards.
- Native local mode is unauthenticated and must remain loopback-only; private multi-user behavior is opt-in. Cloud IAM, real hosted identity and internet webhooks still need staging verification.
- OCR/RAG evaluation datasets are small; recognition, retrieval scores and citation validation are not general accuracy or semantic-truth guarantees.
- Firestore aggregate reads, growing receipts/root indexes and emulator export durability limit scale. Limits/alerts are not spending caps.
- Reviewed Firebase CLI and Pillow advisories remain. Current findings, review expiry and mitigations are recorded in [the security review](security/README.md); the project is not claimed vulnerability-free.
- Linux containers, hosted deployments and complete screen-reader/physical-device review remain unverified. Local Compose uses port 5174 and cannot run beside the authenticated Vite server on that port.
- The preferred future deployment is Vercel frontend plus a full Linux backend on Cloud Run. **Cloud Run requires a billing account even within free quotas.** No billing, deployment or cloud resources have been enabled. [Feasibility and costs](docs/DEPLOYMENT-FEASIBILITY.md).

## Explore the code

[Learning guide](docs/PROJECT-LEARNING-GUIDE.md) | [Architecture](ARCHITECTURE.md) | [Design](docs/DESIGN.md) | [Demo walkthrough](docs/DEMO.md) | [Documentation index](docs/README.md)

The learning guide and early phase reports describe their recorded phase; the current security/publication reports supersede historical scope statements. Source publication was approved by the owner. Deployment and billing require separate approval.
